"""Integration tests for the isolated IntelliBiz API backend."""

from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from openpyxl import Workbook

from intellibiz_backend.app import create_app
from intellibiz_backend.config import Settings


class BackendApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app(Settings(
            max_upload_bytes=10_000,
            max_rows=3,
            max_preview_page_size=2,
            cors_origins=("http://localhost:5173",),
        )))

    def upload_csv(self, content: bytes, filename: str = "sample.csv"):
        return self.client.post(
            "/api/datasets/upload",
            files={"file": (filename, content, "text/csv")},
        )

    def test_sqlite_workspace_survives_restart_with_cleaning_undo_history(self):
        with TemporaryDirectory() as temporary:
            database_path = str(Path(temporary) / "workspace.sqlite3")
            settings = Settings(database_path=database_path)
            with TestClient(create_app(settings)) as first_client:
                upload = first_client.post(
                    "/api/datasets/upload",
                    files={"file": ("orders.csv", b"Region,Sales\nNorth,10\nSouth,5\n", "text/csv")},
                )
                self.assertEqual(upload.status_code, 201, upload.text)
                dataset_id = upload.json()["dataset_id"]
                cleaned = first_client.post(
                    f"/api/datasets/{dataset_id}/clean/apply",
                    json={"operation": "standardize_case", "column": "Region", "strategy": "upper"},
                )
                self.assertEqual(cleaned.status_code, 200, cleaned.text)
                self.assertEqual(first_client.get(f"/api/datasets/{dataset_id}/clean/history").json()["history_depth"], 1)

            with TestClient(create_app(settings)) as restarted_client:
                listing = restarted_client.get("/api/datasets").json()
                self.assertEqual(listing["count"], 1)
                self.assertEqual(listing["datasets"][0]["dataset_id"], dataset_id)
                preview = restarted_client.get(f"/api/datasets/{dataset_id}/preview").json()
                self.assertEqual([row["Region"] for row in preview["rows"]], ["NORTH", "SOUTH"])
                history = restarted_client.get(f"/api/datasets/{dataset_id}/clean/history").json()
                self.assertEqual(history["history_depth"], 1)
                undone = restarted_client.post(f"/api/datasets/{dataset_id}/clean/undo")
                self.assertEqual(undone.status_code, 200, undone.text)
                restored = restarted_client.get(f"/api/datasets/{dataset_id}/preview").json()
                self.assertEqual([row["Region"] for row in restored["rows"]], ["North", "South"])

    def test_health_and_openapi(self):
        self.assertEqual(self.client.get("/api/health").json()["status"], "ok")
        self.assertIn("/api/datasets/upload", self.client.get("/openapi.json").json()["paths"])
        self.assertEqual(self.client.get("/api/config").json()["max_columns"], 100)

    def test_default_upload_limits_are_sized_for_small_business_datasets(self):
        settings = Settings()
        self.assertEqual(settings.max_upload_bytes, 3 * 1024 * 1024)
        self.assertEqual(settings.max_rows, 12_000)
        self.assertEqual(settings.max_columns, 100)

    def test_json_upload_infers_union_schema_and_missing_keys(self):
        response = self.client.post(
            "/api/datasets/upload",
            files={"file": ("records.json", b'[{"item":"A","amount":100},{"item":"B","area":"West","amount":200}]', "application/json")},
        )
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["row_count"], 2)
        self.assertEqual([column["name"] for column in response.json()["columns"]], ["item", "amount", "area"])
        dataset_id = response.json()["dataset_id"]
        profile = self.client.get(f"/api/datasets/{dataset_id}/profile").json()
        self.assertEqual(profile["columns"][1]["total"], 300)
        preview = self.client.get(f"/api/datasets/{dataset_id}/preview?page_size=2").json()
        self.assertIsNone(preview["rows"][0]["area"])

    def test_identifier_named_numeric_columns_are_categorical_dimensions(self):
        response = self.upload_csv(b"postal code,phone,id,Revenue\n12345,9876543210,7,12.5\n23456,8765432109,8,20\n")
        self.assertEqual(response.status_code, 201, response.text)
        profiles = self.client.get(f"/api/datasets/{response.json()['dataset_id']}/profile").json()["columns"]
        self.assertEqual({item["name"]: item["data_type"] for item in profiles}, {
            "postal code": "categorical", "phone": "categorical", "id": "categorical", "Revenue": "numeric",
        })

    def test_record_budget_plan(self):
        upload = self.upload_csv(b"Team,Cost,Value\nA,3,7\nB,4,10\nC,3,7\n")
        dataset_id = upload.json()["dataset_id"]
        plan = self.client.post(f"/api/datasets/{dataset_id}/analysis/budget", json={"cost_field": "Cost", "value_field": "Value", "budget": 6})
        self.assertEqual(plan.status_code, 200, plan.text)
        self.assertEqual(plan.json()["total_cost"], 6)
        self.assertEqual(plan.json()["total_value"], 14)
        self.assertEqual([item["record"]["Team"] for item in plan.json()["selected_records"]], ["A", "C"])
        self.assertEqual([item["source_index"] for item in plan.json()["selected_records"]], [0, 2])
        self.assertEqual(plan.json()["eligible_count"], 3)
        self.assertEqual(plan.json()["candidate_count"], 3)
        self.assertEqual(plan.json()["omitted_count"], 0)

    def test_numeric_measure_bst_range_search_returns_real_records_and_match_count(self):
        upload = self.upload_csv(b"Row ID,Order ID,Sales,Profit\n1,O-1,10,2\n2,O-2,20,5\n3,O-3,30,8\n")
        self.assertEqual(upload.status_code, 201, upload.text)
        dataset_id = upload.json()["dataset_id"]
        result = self.client.post(
            f"/api/datasets/{dataset_id}/workflows",
            json={"topic": "bst", "field": "Sales", "range_min": "10", "range_max": "20", "item_limit": 1},
        )
        self.assertEqual(result.status_code, 200, result.text)
        output = result.json()["output"]
        self.assertEqual(output["indexed_count"], 3)
        self.assertEqual(output["range_count"], 2)
        self.assertTrue(output["range_truncated"])
        self.assertEqual([item["record"]["Order ID"] for item in output["range"]], ["O-1"])

    def test_budget_plan_reports_when_candidate_limit_bounds_optimality(self):
        upload = self.upload_csv(b"Team,Cost,Value\nA,3,7\nB,4,10\nC,3,7\n")
        dataset_id = upload.json()["dataset_id"]
        plan = self.client.post(f"/api/datasets/{dataset_id}/analysis/budget", json={
            "cost_field": "Cost", "value_field": "Value", "budget": 6, "item_limit": 2,
        })
        self.assertEqual(plan.status_code, 200, plan.text)
        result = plan.json()
        self.assertEqual(result["eligible_count"], 3)
        self.assertEqual(result["candidate_count"], 2)
        self.assertEqual(result["omitted_count"], 1)
        self.assertTrue(result["candidates_truncated"])
        self.assertEqual(result["total_cost"], 4)
        self.assertEqual(result["total_value"], 10)
        self.assertEqual([item["record"]["Team"] for item in result["selected_records"]], ["B"])

    def test_budget_plan_reports_totals_in_the_same_cents_used_for_selection(self):
        upload = self.upload_csv(b"item,cost,value\nA,1.004,2.006\n")
        dataset_id = upload.json()["dataset_id"]
        plan = self.client.post(f"/api/datasets/{dataset_id}/analysis/budget", json={
            "cost_field": "cost", "value_field": "value", "budget": 1,
        })
        self.assertEqual(plan.status_code, 200, plan.text)
        result = plan.json()
        self.assertEqual(result["total_cost"], 1)
        self.assertEqual(result["total_value"], 2.01)
        self.assertEqual(result["selected_records"][0]["cost"], 1)
        self.assertEqual(result["selected_records"][0]["record"]["cost"], 1.004)

    def test_cleaning_queue_runs_fifo_and_commits_atomically_with_undo(self):
        upload = self.upload_csv(b"Team,Revenue,Cost\nA,100,40\nA,100,40\nB,80,30\n")
        self.assertEqual(upload.status_code, 201, upload.text)
        dataset_id = upload.json()["dataset_id"]
        result = self.client.post(f"/api/datasets/{dataset_id}/clean/queue", json={"steps": [
            {"operation": "remove_duplicates"},
            {"operation": "derive_measure", "new_name": "Margin", "expression": "x1 - x2", "bindings": {"x1": "Revenue", "x2": "Cost"}},
        ]})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["applied_steps"], ["remove_duplicates", "derive_measure"])
        self.assertEqual(result.json()["rows_after"], 2)
        preview = self.client.get(f"/api/datasets/{dataset_id}/preview", params={"page_size": 2}).json()
        self.assertEqual([row["Margin"] for row in preview["rows"]], [60, 50])
        self.assertEqual(self.client.post(f"/api/datasets/{dataset_id}/clean/undo").json()["dataset"]["row_count"], 3)

    def test_json_and_column_limit_validation(self):
        self.assertEqual(self.client.post("/api/datasets/upload", files={"file": ("rows.json", b'{bad', "application/json")}).status_code, 422)
        app = create_app(Settings(max_columns=2, cors_origins=("http://localhost:5173",)))
        client = TestClient(app)
        too_wide = client.post("/api/datasets/upload", files={"file": ("rows.json", b'[{"a":1,"b":2,"c":3}]', "application/json")})
        self.assertEqual(too_wide.status_code, 422)
        self.assertIn("limit is 2", too_wide.json()["detail"])

    def test_csv_normalizes_blank_duplicate_and_unusual_headers_with_original_mapping(self):
        response = self.upload_csv('Name, name ,,A/B\nNorth,South,west,1\n'.encode())
        self.assertEqual(response.status_code, 201, response.text)
        body = response.json()
        self.assertEqual([column["name"] for column in body["columns"]], ["Name", "name (2)", "Column 3", "A/B"])
        self.assertEqual(body["original_column_names"], {"Name": "Name", "name (2)": " name ", "Column 3": "", "A/B": "A/B"})
        preview = self.client.get(f"/api/datasets/{body['dataset_id']}/preview", params={"page_size": 2}).json()
        self.assertEqual(preview["rows"][0], {"Name": "North", "name (2)": "South", "Column 3": "west", "A/B": 1})

    def test_json_rejects_duplicate_object_keys_instead_of_silently_overwriting(self):
        response = self.client.post(
            "/api/datasets/upload",
            files={"file": ("duplicate.json", b'[{"amount":1,"amount":2}]', "application/json")},
        )
        self.assertEqual(response.status_code, 422)
        self.assertIn("duplicate column name", response.json()["detail"])

    def test_cleaning_preview_apply_undo_and_reset_preserve_original(self):
        upload = self.upload_csv(b"item,amount\n A ,100\nB,\nB,300\n")
        dataset_id = upload.json()["dataset_id"]
        preview = self.client.post(f"/api/datasets/{dataset_id}/clean/preview", json={"operation": "fill_missing", "column": "amount", "strategy": "mean"})
        self.assertEqual(preview.status_code, 200, preview.text)
        self.assertEqual(preview.json()["affected_values"], 1)
        preview_url = f"/api/datasets/{dataset_id}/preview?page=1&page_size=2"
        self.assertEqual(self.client.get(preview_url).json()["rows"][1]["amount"], None)
        applied = self.client.post(f"/api/datasets/{dataset_id}/clean/apply", json={"operation": "fill_missing", "column": "amount", "strategy": "mean"})
        self.assertEqual(applied.status_code, 200, applied.text)
        self.assertEqual(applied.json()["dataset"]["row_count"], 3)
        self.assertEqual(self.client.get(preview_url).json()["rows"][1]["amount"], 200)
        undone = self.client.post(f"/api/datasets/{dataset_id}/clean/undo")
        self.assertEqual(undone.status_code, 200, undone.text)
        self.assertIsNone(self.client.get(preview_url).json()["rows"][1]["amount"])

        removed = self.client.post(f"/api/datasets/{dataset_id}/clean/apply", json={"operation": "remove_duplicates"})
        self.assertEqual(removed.json()["removed_rows"], 0)
        self.client.post(f"/api/datasets/{dataset_id}/clean/apply", json={"operation": "trim_text", "column": "item"})
        self.assertEqual(self.client.get(preview_url).json()["rows"][0]["item"], "A")
        self.client.post(f"/api/datasets/{dataset_id}/clean/reset")
        self.assertEqual(self.client.get(preview_url).json()["rows"][0]["item"], " A ")

    def test_cleaning_undo_stack_restores_multiple_states_in_lifo_order(self):
        upload = self.upload_csv(b"item,amount\n A ,\nB,10\nC,20\n")
        dataset_id = upload.json()["dataset_id"]
        base = f"/api/datasets/{dataset_id}"
        trimmed = self.client.post(f"{base}/clean/apply", json={"operation": "trim_text", "column": "item"})
        self.assertEqual(trimmed.status_code, 200, trimmed.text)
        self.assertEqual(trimmed.json()["history_depth"], 1)
        filled = self.client.post(f"{base}/clean/apply", json={"operation": "fill_missing", "column": "amount", "strategy": "constant", "value": 0})
        self.assertEqual(filled.status_code, 200, filled.text)
        self.assertEqual(filled.json()["history_depth"], 2)

        undo_fill = self.client.post(f"{base}/clean/undo")
        self.assertEqual(undo_fill.json()["history_depth"], 1)
        rows = self.client.get(f"{base}/preview?page_size=2").json()["rows"]
        self.assertEqual(rows[0]["item"], "A")
        self.assertIsNone(rows[0]["amount"])
        undo_trim = self.client.post(f"{base}/clean/undo")
        self.assertEqual(undo_trim.json()["history_depth"], 0)
        rows = self.client.get(f"{base}/preview?page_size=2").json()["rows"]
        self.assertEqual(rows[0]["item"], " A ")
        self.assertIsNone(rows[0]["amount"])

    def test_cleaning_rejects_invalid_conversion_without_partial_changes(self):
        upload = self.upload_csv(b"amount\n100\nbad\n")
        dataset_id = upload.json()["dataset_id"]
        result = self.client.post(f"/api/datasets/{dataset_id}/clean/apply", json={"operation": "convert_type", "column": "amount", "strategy": "numeric"})
        self.assertEqual(result.status_code, 422)
        rows = self.client.get(f"/api/datasets/{dataset_id}/preview?page_size=2").json()["rows"]
        self.assertEqual(rows[0]["amount"], "100")

    def test_duplicate_removal_preview_apply_and_undo(self):
        upload = self.upload_csv(b"item,amount\nA,10\nA,10\nB,20\n")
        dataset_id = upload.json()["dataset_id"]
        preview = self.client.post(
            f"/api/datasets/{dataset_id}/clean/preview",
            json={"operation": "remove_duplicates"},
        )
        self.assertEqual(preview.status_code, 200, preview.text)
        self.assertEqual(preview.json()["removed_rows"], 1)
        self.assertEqual(preview.json()["rows_after"], 2)
        self.assertEqual(len(preview.json()["after_sample"]), 2)
        self.assertEqual(self.client.get(f"/api/datasets/{dataset_id}/profile").json()["dataset"]["row_count"], 3)

        applied = self.client.post(
            f"/api/datasets/{dataset_id}/clean/apply",
            json={"operation": "remove_duplicates"},
        )
        self.assertEqual(applied.status_code, 200, applied.text)
        self.assertEqual(applied.json()["removed_rows"], 1)
        self.assertEqual(applied.json()["dataset"]["row_count"], 2)

        undone = self.client.post(f"/api/datasets/{dataset_id}/clean/undo")
        self.assertEqual(undone.status_code, 200, undone.text)
        self.assertEqual(undone.json()["dataset"]["row_count"], 3)

    def test_visualizations_aggregate_and_plot_actual_uploaded_values(self):
        upload = self.upload_csv(b"region,day,revenue,cost\nWest,2025-02-01,200,100\nEast,2025-01-01,100,50\nEast,2025-03-01,300,150\n")
        dataset_id = upload.json()["dataset_id"]
        bar = self.client.post(f"/api/datasets/{dataset_id}/visualization", json={"chart_type": "bar", "x_column": "region", "y_column": "revenue", "aggregation": "sum"})
        self.assertEqual(bar.status_code, 200, bar.text)
        self.assertEqual(bar.json()["points"][0], {"label": "East", "value": 400.0, "series": None, "x": None, "y": None})

        line = self.client.post(f"/api/datasets/{dataset_id}/visualization", json={"chart_type": "line", "x_column": "day", "y_column": "revenue", "aggregation": "sum"})
        self.assertEqual([point["label"] for point in line.json()["points"]], ["2025-01-01T00:00:00", "2025-02-01T00:00:00", "2025-03-01T00:00:00"])

        scatter = self.client.post(f"/api/datasets/{dataset_id}/visualization", json={"chart_type": "scatter", "x_column": "revenue", "y_column": "cost"})
        self.assertEqual(scatter.status_code, 200, scatter.text)
        self.assertEqual(len(scatter.json()["points"]), 3)
        histogram = self.client.post(f"/api/datasets/{dataset_id}/visualization", json={"chart_type": "histogram", "y_column": "revenue"})
        self.assertEqual(sum(point["value"] for point in histogram.json()["points"]), 3)
        box = self.client.post(f"/api/datasets/{dataset_id}/visualization", json={"chart_type": "box_plot", "y_column": "revenue"})
        self.assertEqual(box.json()["statistics"]["median"], 200)
        heatmap = self.client.post(f"/api/datasets/{dataset_id}/visualization", json={"chart_type": "heatmap"})
        self.assertEqual(heatmap.json()["statistics"]["matrix"][0][1], 1)

    def test_visualization_rejects_incompatible_fields_and_negative_doughnut_values(self):
        upload = self.upload_csv(b"market,profit\nNorth,-5\nSouth,10\n")
        dataset_id = upload.json()["dataset_id"]
        invalid = self.client.post(f"/api/datasets/{dataset_id}/visualization", json={"chart_type": "scatter", "x_column": "market", "y_column": "profit"})
        self.assertEqual(invalid.status_code, 422)
        doughnut = self.client.post(f"/api/datasets/{dataset_id}/visualization", json={"chart_type": "doughnut", "x_column": "market", "y_column": "profit", "aggregation": "sum"})
        self.assertEqual(doughnut.status_code, 422)

    def test_csv_upload_profile_preview_and_delete(self):
        response = self.upload_csv(
            b"amount,category,day\n10,A,2024-01-01\n20,A,2024-01-02\n20,A,2024-01-02\n"
        )
        self.assertEqual(response.status_code, 201, response.text)
        metadata = response.json()
        self.assertEqual(metadata["filename"], "sample.csv")
        self.assertEqual(metadata["row_count"], 3)
        self.assertEqual([c["data_type"] for c in metadata["columns"]], ["numeric", "categorical", "date"])

        profile = self.client.get(f"/api/datasets/{metadata['dataset_id']}/profile").json()
        amount = profile["columns"][0]
        self.assertEqual((amount["minimum"], amount["maximum"], amount["mean"], amount["median"]), (10, 20, 50 / 3, 20))
        self.assertEqual(amount["total"], 50)
        self.assertEqual(profile["duplicate_row_count"], 1)
        self.assertIn("duplicate_rows", [finding["code"] for finding in profile["quality_findings"]])

        first = self.client.get(f"/api/datasets/{metadata['dataset_id']}/preview?page=1&page_size=2")
        second = self.client.get(f"/api/datasets/{metadata['dataset_id']}/preview?page=2&page_size=2")
        self.assertEqual(len(first.json()["rows"]), 2)
        self.assertEqual(first.json()["rows"][0]["amount"], 10)
        self.assertIsInstance(first.json()["rows"][0]["amount"], int)
        self.assertEqual(first.json()["rows"][0]["day"], "2024-01-01T00:00:00")
        self.assertEqual(second.json()["rows"][0]["day"], "2024-01-02T00:00:00")
        self.assertEqual(self.client.get("/api/datasets").json()["count"], 1)
        self.assertEqual(self.client.delete(f"/api/datasets/{metadata['dataset_id']}").status_code, 200)
        self.assertEqual(self.client.get(f"/api/datasets/{metadata['dataset_id']}/profile").status_code, 404)

    def test_uploaded_profile_is_reused_and_cleaning_invalidates_it(self):
        import intellibiz_backend.routes as routes

        original_builder = routes.build_profile
        with patch("intellibiz_backend.routes.build_profile", wraps=original_builder) as build_profile:
            upload = self.upload_csv(b"team,amount\nNorth,10\nSouth,\n")
            self.assertEqual(upload.status_code, 201, upload.text)
            dataset_id = upload.json()["dataset_id"]
            self.assertEqual(build_profile.call_count, 1, "upload should create the initial reusable profile")
            first = self.client.get(f"/api/datasets/{dataset_id}/profile")
            second = self.client.get(f"/api/datasets/{dataset_id}/profile")
            self.assertEqual(first.status_code, 200)
            self.assertEqual(second.status_code, 200)
            self.assertEqual(first.json(), second.json())
            self.assertEqual(build_profile.call_count, 1, "profile GETs should not rescan unchanged rows")

            cleaned = self.client.post(
                f"/api/datasets/{dataset_id}/clean/apply",
                json={"operation": "fill_missing", "column": "amount", "strategy": "constant", "value": 5},
            )
            self.assertEqual(cleaned.status_code, 200, cleaned.text)
            refreshed = self.client.get(f"/api/datasets/{dataset_id}/profile").json()
            self.assertEqual(refreshed["columns"][1]["total"], 15)
            undone = self.client.post(f"/api/datasets/{dataset_id}/clean/undo")
            self.assertEqual(undone.status_code, 200)
            restored = self.client.get(f"/api/datasets/{dataset_id}/profile").json()
            self.assertEqual(restored["columns"][1]["missing_count"], 1)

    def test_missing_values_and_different_schema(self):
        response = self.upload_csv(b"label,score\nx,\ny,3\n")
        self.assertEqual(response.status_code, 201, response.text)
        profile = self.client.get(f"/api/datasets/{response.json()['dataset_id']}/profile").json()
        self.assertEqual(profile["columns"][0]["data_type"], "categorical")
        self.assertEqual(profile["columns"][1]["missing_count"], 1)
        self.assertEqual(profile["columns"][1]["minimum"], 3)
        preview = self.client.get(
            f"/api/datasets/{response.json()['dataset_id']}/preview?page_size=2"
        ).json()
        self.assertIsNone(preview["rows"][0]["score"])

    def test_group_analysis_uses_uploaded_rows_and_handles_missing_values(self):
        response = self.upload_csv(b"team,amount\nNorth,10\nNorth,30\nSouth,\n")
        dataset_id = response.json()["dataset_id"]
        result = self.client.get(
            f"/api/datasets/{dataset_id}/analysis",
            params={"group_by": "team", "metric": "average", "measure": "amount"},
        )
        self.assertEqual(result.status_code, 200, result.text)
        body = result.json()
        self.assertEqual(body["groups"][0]["value"], "North")
        self.assertEqual(body["groups"][0]["record_count"], 2)
        self.assertEqual(body["groups"][0]["total"], 40)
        self.assertEqual(body["groups"][0]["average"], 20)
        self.assertEqual(body["groups"][1]["value"], "South")
        self.assertIsNone(body["groups"][1]["average"])

        invalid = self.client.get(
            f"/api/datasets/{dataset_id}/analysis",
            params={"group_by": "amount"},
        )
        self.assertEqual(invalid.status_code, 422)

        ordered = self.upload_csv(b"team,amount\nNorth,30\nSouth,10\n")
        lowest = self.client.get(f"/api/datasets/{ordered.json()['dataset_id']}/analysis", params={"group_by": "team", "metric": "total", "measure": "amount", "order": "asc"})
        self.assertEqual(lowest.json()["groups"][0]["value"], "South")

    def test_group_analysis_builds_bounded_two_level_tree_from_selected_columns(self):
        upload = self.upload_csv(
            b"region,category,sales\nNorth,A,5\nNorth,B,7\nNorth,,2\n"
        )
        dataset_id = upload.json()["dataset_id"]
        response = self.client.get(
            f"/api/datasets/{dataset_id}/analysis",
            params={"group_by": "region", "child_by": "category", "metric": "total", "measure": "sales"},
        )
        self.assertEqual(response.status_code, 200, response.text)
        north = response.json()["groups"][0]
        self.assertEqual((north["value"], north["record_count"], north["total"]), ("North", 3, 14.0))
        self.assertEqual(response.json()["child_group_by"], "category")
        children = {child["value"]: child for child in north["children"]}
        self.assertEqual(children["A"]["total"], 5.0)
        self.assertEqual(children["B"]["total"], 7.0)
        self.assertEqual(children[None]["record_count"], 1)
        self.assertEqual(self.client.get(
            f"/api/datasets/{dataset_id}/analysis",
            params={"group_by": "region", "child_by": "region"},
        ).status_code, 422)

    def test_group_aggregation_cache_is_bounded_by_dataset_version_and_invalidated_on_delete(self):
        from intellibiz_backend.routes import build_group_analysis

        upload = self.upload_csv(b"team,amount\nNorth,10\nSouth,20\n")
        dataset_id = upload.json()["dataset_id"]
        with patch("intellibiz_backend.routes.build_group_analysis", wraps=build_group_analysis) as calculate:
            first = self.client.get(f"/api/datasets/{dataset_id}/analysis", params={"group_by": "team", "metric": "total", "measure": "amount"})
            second = self.client.get(f"/api/datasets/{dataset_id}/analysis", params={"group_by": "team", "metric": "total", "measure": "amount"})
            self.assertEqual(first.json(), second.json())
            self.assertEqual(calculate.call_count, 1)
            cleaned = self.client.post(f"/api/datasets/{dataset_id}/clean/apply", json={"operation": "standardize_case", "column": "team", "strategy": "lower"})
            self.assertEqual(cleaned.status_code, 200, cleaned.text)
            refreshed = self.client.get(f"/api/datasets/{dataset_id}/analysis", params={"group_by": "team", "metric": "total", "measure": "amount"})
            self.assertEqual({group["value"] for group in refreshed.json()["groups"]}, {"north", "south"})
            self.assertEqual(calculate.call_count, 2)
        self.client.delete(f"/api/datasets/{dataset_id}")
        self.assertEqual(len(self.client.app.state.dataset_store.result_cache), 0)

    def test_dataset_store_replacement_invalidates_cached_results_for_reused_identity(self):
        from intellibiz_backend.models import ColumnMetadata, DatasetMetadata
        from intellibiz_backend.storage import DatasetStore, StoredDataset

        store = DatasetStore()
        metadata = DatasetMetadata(
            dataset_id="reused-id", filename="first.csv", row_count=1,
            column_count=1, columns=[ColumnMetadata(name="value", data_type="numeric")],
        )
        store.add(StoredDataset(metadata=metadata, rows=[{"value": 1}]))
        key = ("reused-id", 0, "group", "value")
        store.result_cache.put(key, {"total": 1})

        replacement_metadata = metadata.model_copy(update={"filename": "replacement.csv"})
        store.add(StoredDataset(metadata=replacement_metadata, rows=[{"value": 2}]))

        self.assertIsNone(store.result_cache.get(key))

    def test_result_cache_is_bounded_and_refreshes_lru_order_on_read(self):
        from intellibiz_backend.storage import BoundedResultCache

        cache = BoundedResultCache(max_entries=2)
        cache.put(("a",), {"value": 1})
        cache.put(("b",), {"value": 2})
        self.assertEqual(cache.get(("a",)), {"value": 1})
        cache.put(("c",), {"value": 3})
        self.assertEqual(len(cache), 2)
        self.assertIsNone(cache.get(("b",)))
        self.assertEqual(cache.get(("a",)), {"value": 1})

    def test_trie_autocomplete_uses_bounded_casefolded_dataset_values(self):
        upload = self.upload_csv(b"region,amount\nNorthwest,10\nNorth,20\nSouth,40\n")
        dataset_id = upload.json()["dataset_id"]
        response = self.client.get(f"/api/datasets/{dataset_id}/suggest", params={"field_name": "region", "prefix": "no", "limit": 5})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["values"], ["North", "Northwest"])
        self.assertEqual(self.client.get(f"/api/datasets/{dataset_id}/suggest", params={"field_name": "amount", "prefix": "1"}).status_code, 422)
        self.assertEqual(self.client.get(f"/api/datasets/{dataset_id}/suggest", params={"field_name": "region", "prefix": "x"}).json()["values"], [])
        cleaned = self.client.post(f"/api/datasets/{dataset_id}/clean/apply", json={"operation": "standardize_case", "column": "region", "strategy": "lower"})
        self.assertEqual(cleaned.status_code, 200, cleaned.text)
        refreshed = self.client.get(f"/api/datasets/{dataset_id}/suggest", params={"field_name": "region", "prefix": "n"})
        self.assertEqual(refreshed.json()["values"], ["north", "northwest"])

    def test_uploaded_schema_drives_search_sorts_and_priority_queue_ranking(self):
        upload = self.upload_csv(
            b"item,amount,market\nA,100,East\nB,300,West\nC,,East\n"
        )
        self.assertEqual(upload.status_code, 201, upload.text)
        dataset_id = upload.json()["dataset_id"]

        linear = self.client.get(
            f"/api/datasets/{dataset_id}/search",
            params={"field_name": "item", "target": "B", "algorithm": "linear"},
        )
        self.assertEqual(linear.status_code, 200, linear.text)
        self.assertEqual(linear.json()["records"][0]["amount"], 300)
        self.assertEqual(linear.json()["comparisons"], 3)
        self.assertEqual(len(linear.json()["trace"]), 3)
        self.assertEqual(linear.json()["trace"][-1]["source_index"], 2)

        binary = self.client.get(
            f"/api/datasets/{dataset_id}/search",
            params={"field_name": "amount", "target": "300", "algorithm": "binary"},
        )
        self.assertEqual(binary.status_code, 200, binary.text)
        self.assertEqual(binary.json()["records"][0]["item"], "B")
        self.assertTrue(binary.json()["trace"])
        self.assertIn("low", binary.json()["trace"][0])

        for algorithm in ("merge", "priority_queue"):
            ranked = self.client.get(
                f"/api/datasets/{dataset_id}/rank",
                params={"field_name": "amount", "algorithm": algorithm, "order": "desc", "limit": 2},
            )
            self.assertEqual(ranked.status_code, 200, ranked.text)
            self.assertEqual(ranked.json()["records"][0]["item"], "B")
            self.assertEqual(ranked.json()["eligible_count"], 2)
            self.assertEqual(ranked.json()["excluded_count"], 1)
            self.assertTrue(ranked.json()["trace"], algorithm)
            self.assertIn("first up to 12", ranked.json()["trace_scope"])

        merge_segment = self.client.get(
            f"/api/datasets/{dataset_id}/rank",
            params={"field_name": "amount", "algorithm": "merge", "order": "desc", "limit": 2,
                    "group_field": "market", "group_value": "East"},
        )
        self.assertEqual(merge_segment.status_code, 200, merge_segment.text)
        self.assertEqual([row["item"] for row in merge_segment.json()["records"]], ["A"])
        self.assertEqual(merge_segment.json()["eligible_count"], 1)

        unsupported_sort = self.client.get(
            f"/api/datasets/{dataset_id}/rank",
            params={"field_name": "amount", "algorithm": "quick", "order": "desc", "limit": 2},
        )
        self.assertEqual(unsupported_sort.status_code, 422)

    def test_business_rankings_support_full_pages_segment_review_and_csv_export(self):
        upload = self.upload_csv(
            b"category,product,profit\nFurniture,Chair,30\nFurniture,Desk,10\nTechnology,Router,50\n"
        )
        dataset_id = upload.json()["dataset_id"]
        first_page = self.client.get(
            f"/api/datasets/{dataset_id}/rank",
            params={"field_name": "profit", "algorithm": "merge", "order": "desc", "limit": 2},
        )
        self.assertEqual(first_page.status_code, 200, first_page.text)
        self.assertEqual([row["product"] for row in first_page.json()["records"]], ["Router", "Chair"])
        self.assertEqual(first_page.json()["eligible_count"], 3)
        second_page = self.client.get(
            f"/api/datasets/{dataset_id}/rank",
            params={"field_name": "profit", "algorithm": "merge", "order": "desc", "limit": 2, "offset": 2},
        )
        self.assertEqual([row["product"] for row in second_page.json()["records"]], ["Desk"])
        segment = self.client.get(
            f"/api/datasets/{dataset_id}/rank",
            params={"field_name": "profit", "algorithm": "merge", "order": "desc", "limit": 2, "group_field": "category", "group_value": "Furniture"},
        )
        self.assertEqual(segment.status_code, 200, segment.text)
        self.assertEqual([row["product"] for row in segment.json()["records"]], ["Chair", "Desk"])
        self.assertEqual(segment.json()["eligible_count"], 2)
        exported = self.client.get(
            f"/api/datasets/{dataset_id}/rank/export",
            params={"field_name": "profit", "algorithm": "merge", "order": "desc", "group_field": "category", "group_value": "Furniture"},
        )
        self.assertEqual(exported.status_code, 200, exported.text)
        self.assertTrue(exported.headers["content-type"].startswith("text/csv"))
        self.assertIn("Furniture,Chair,30", exported.text)
        self.assertLess(exported.text.index("Furniture,Chair,30"), exported.text.index("Furniture,Desk,10"))

    def test_stack_formula_calculates_uploaded_column_values(self):
        upload = self.upload_csv(b"amount\n100\n200\n300\n")
        self.assertEqual(upload.status_code, 201, upload.text)
        dataset_id = upload.json()["dataset_id"]
        result = self.client.post(
            f"/api/datasets/{dataset_id}/formula",
            json={"expression": "x1", "fields": {"x1": "amount"}},
        )
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["postfix"], "x1")
        self.assertEqual(result.json()["total"], 600)
        self.assertEqual(result.json()["average"], 200)
        self.assertEqual(result.json()["maximum"], 300)
        self.assertEqual([row["result"] for row in result.json()["row_results"]], [100, 200, 300])
        self.assertEqual(result.json()["row_results"][1]["source_index"], 1)
        self.assertEqual(result.json()["stack_trace"][-1]["stack"], [100])

        unsafe = self.client.post(
            f"/api/datasets/{dataset_id}/formula",
            json={"expression": "__import__(x1)", "fields": {"x1": "amount"}},
        )
        self.assertEqual(unsafe.status_code, 422)

    def test_formula_workbench_returns_row_values_and_real_postfix_stack_trace(self):
        upload = self.upload_csv(b"revenue,cost\n100,40\n200,50\n300,\n")
        dataset_id = upload.json()["dataset_id"]
        response = self.client.post(f"/api/datasets/{dataset_id}/formula", json={"expression": "x1 - x2", "fields": {"x1": "revenue", "x2": "cost"}})
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result["postfix"], "x1 x2 -")
        self.assertEqual([row["result"] for row in result["row_results"]], [60, 150])
        self.assertEqual([row["source_index"] for row in result["row_results"]], [0, 1])
        self.assertEqual(result["skipped_rows"], 1)
        self.assertEqual(result["skipped_row_details"], [{"source_index": 2, "missing_fields": ["cost"]}])
        self.assertEqual([step["token"] for step in result["stack_trace"]], ["x1", "x2", "-"])
        self.assertEqual(result["stack_trace"][-1]["stack"], [60])
        divided_by_zero = self.client.post(f"/api/datasets/{dataset_id}/formula", json={"expression": "x1 / (x2 - x2)", "fields": {"x1": "revenue", "x2": "cost"}})
        self.assertEqual(divided_by_zero.status_code, 200, divided_by_zero.text)
        self.assertEqual(divided_by_zero.json()["invalid_rows"], 2)
        self.assertEqual([row["source_index"] for row in divided_by_zero.json()["invalid_row_details"]], [0, 1])

    def test_wildcard_cors_never_uses_credentials(self):
        app = create_app(Settings(cors_origins=("*",)))
        cors = next(middleware for middleware in app.user_middleware if middleware.cls.__name__ == "CORSMiddleware")
        self.assertFalse(cors.kwargs["allow_credentials"])

    def test_excel_upload_and_json_serialization(self):
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(["when", "value"])
        sheet.append([__import__("datetime").date(2025, 1, 2), 4.5])
        payload = BytesIO()
        workbook.save(payload)
        response = self.client.post(
            "/api/datasets/upload",
            files={"file": ("dates.xlsx", payload.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        self.assertEqual(response.status_code, 201, response.text)
        dataset_id = response.json()["dataset_id"]
        preview = self.client.get(f"/api/datasets/{dataset_id}/preview?page_size=2").json()
        self.assertEqual(preview["rows"][0]["when"], "2025-01-02T00:00:00")

    def test_invalid_empty_malformed_and_unsupported_files(self):
        self.assertEqual(self.upload_csv(b"").status_code, 422)
        self.assertEqual(self.upload_csv(b"\n").status_code, 422)
        self.assertEqual(self.upload_csv(b"a,b\n1\n").status_code, 422)
        self.assertEqual(self.upload_csv(b"a\n1\n", "bad.txt").status_code, 415)
        self.assertEqual(self.upload_csv(b"a\n1\n", "legacy.xls").status_code, 422)
        self.assertEqual(self.upload_csv(b"a,b\na,b\n", "broken.xlsx").status_code, 422)

    def test_row_file_and_preview_limits(self):
        self.assertEqual(self.upload_csv(b"a\n1\n2\n3\n4\n").status_code, 422)
        self.assertEqual(self.upload_csv(b"a\n" + b"x" * 10_100 + b"\n").status_code, 413)
        response = self.upload_csv(b"a\n1\n2\n")
        dataset_id = response.json()["dataset_id"]
        self.assertEqual(self.client.get(f"/api/datasets/{dataset_id}/preview?page_size=3").status_code, 422)
        self.assertEqual(self.client.get(f"/api/datasets/{dataset_id}/preview?page=0").status_code, 422)

    def test_not_found_and_safe_filename(self):
        self.assertEqual(self.client.get("/api/datasets/missing/preview").status_code, 404)
        self.assertEqual(self.client.delete("/api/datasets/missing").status_code, 404)
        response = self.client.post(
            "/api/datasets/upload",
            files={"file": (r"C:\\fakepath\\owned.csv", b"x\n1\n", "text/csv")},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["filename"], "owned.csv")

    def test_dataset_workflows_use_linked_lists_queues_and_recursion_for_uploaded_rows(self):
        upload = self.upload_csv(b"source,dest,segment,quantity,profit,order_date,ship_date\nA,B,East,3,6,2025-01-01,2025-01-03\nB,C,West,2,5,2025-01-02,2025-01-04\nC,D,East,1,4,2025-01-03,2025-01-05\n")
        self.assertEqual(upload.status_code, 201, upload.text)
        dataset_id = upload.json()["dataset_id"]
        def run(topic, **params):
            return self.client.post(f"/api/datasets/{dataset_id}/workflows", json={"topic": topic, **params})
        linked = run("linked_list", field="segment")
        self.assertEqual(linked.status_code, 200, linked.text)
        self.assertEqual(linked.json()["output"]["stored_count"], 3)
        queue = run("queue", field="segment")
        self.assertEqual(queue.status_code, 200, queue.text)
        self.assertEqual(queue.json()["output"]["dequeue_order_preview"][0]["value"], "East")
        recursive = run("recursion", field="quantity")
        self.assertEqual(recursive.status_code, 200, recursive.text)
        self.assertEqual(recursive.json()["output"]["iterative"]["total"], 6)

    def test_dataset_workflows_build_product_price_bst_traversals_and_relationship_graph(self):
        upload = self.upload_csv(b"source,dest,segment,product,price,quantity,profit,order_date,ship_date\nA,B,East,Desk,30,3,6,2025-01-01,2025-01-03\nB,C,West,Chair,10,2,5,2025-01-02,2025-01-04\nC,D,East,Lamp,20,1,4,2025-01-03,2025-01-05\n")
        dataset_id = upload.json()["dataset_id"]
        def run(topic, **params):
            return self.client.post(f"/api/datasets/{dataset_id}/workflows", json={"topic": topic, **params})
        index = run("binary_tree", source_field="product", field="price").json()
        self.assertEqual(index["output"]["root_value"], 20)
        self.assertEqual(index["output"]["tree_nodes"][0]["left_value"], 10)
        self.assertEqual(index["output"]["tree_nodes"][0]["right_value"], 30)
        inorder = run("tree_traversal", source_field="product", field="price", traversal="inorder").json()
        self.assertEqual([record["label"] for record in inorder["output"]["records"]], ["Chair", "Lamp", "Desk"])
        self.assertEqual([record["value"] for record in inorder["output"]["records"]], [10, 20, 30])
        preorder = run("tree_traversal", source_field="product", field="price", traversal="preorder").json()
        self.assertEqual([node["value"] for node in preorder["output"]["traversal_nodes"]], [20, 10, 30])
        self.assertEqual(preorder["output"]["root_value"], 20)
        postorder = run("tree_traversal", source_field="product", field="price", traversal="postorder").json()
        self.assertEqual([node["value"] for node in postorder["output"]["traversal_nodes"]], [10, 30, 20])
        self.assertEqual(postorder["output"]["traversal_nodes"][-1]["subtree_product_count"], 3)
        bst = run("bst", field="profit", target="5").json()
        self.assertEqual(bst["output"]["inorder_values"], [4, 5, 6])
        self.assertEqual(bst["output"]["found_record"]["segment"], "West")
        graph = run("graph", source_field="source", target_field="dest", target="A").json()
        self.assertEqual(graph["output"]["adjacency_list"]["B"], ["A", "C"])
        bfs = run("bfs", source_field="source", target_field="dest", target="A", destination="D", max_hops=2).json()["output"]
        self.assertEqual(bfs["traversal"], ["A", "B", "C", "D"])
        self.assertEqual(bfs["shortest_unweighted_distance"], {"A": 0, "B": 1, "C": 2, "D": 3})
        self.assertEqual(bfs["fewest_hops_path"], ["A", "B", "C", "D"])
        self.assertEqual(bfs["within_hops"], ["A", "B", "C"])
        self.assertTrue(any(item["action"] == "discover_and_enqueue" for item in bfs["trace"]))
        bst = run("bst", field="profit", target="5").json()["output"]
        self.assertEqual(bst["found_record"]["segment"], "West")
        self.assertEqual(bst["search_path"][-1]["direction"], "found")
        self.assertEqual(bst["search_comparison_count"], len(bst["search_path"]))

    def test_dsa_workflows_enforce_distinct_phase_three_business_use_cases(self):
        upload = self.upload_csv(
            b"Row ID,Order ID,region,sales\n1,O-1,North,10\n2,O-1,South,30\n3,O-2,South,5\n"
        )
        dataset_id = upload.json()["dataset_id"]
        def run(topic, **params):
            return self.client.post(f"/api/datasets/{dataset_id}/workflows", json={"topic": topic, **params})

        linear = run("linear_search", field="region", target="North")
        self.assertEqual(linear.status_code, 200, linear.text)
        self.assertEqual(linear.json()["output"]["algorithm"], "linear")
        self.assertEqual(linear.json()["output"]["match_count"], 1)

        binary = run("binary_search", field="Row ID", target="3")
        self.assertEqual(binary.status_code, 200, binary.text)
        self.assertEqual(binary.json()["output"]["algorithm"], "binary")
        self.assertEqual(binary.json()["output"]["match_count"], 1)
        self.assertEqual(binary.json()["output"]["records"][0]["Order ID"], "O-2")
        repeated_order_id = run("binary_search", field="Order ID", target="O-1")
        self.assertEqual(repeated_order_id.status_code, 422)

        merged = run("merge_sort", field="sales")
        self.assertEqual(merged.status_code, 200, merged.text)
        self.assertEqual(merged.json()["output"]["rows_sorted"], 3)
        self.assertEqual(merged.json()["output"]["records"][0]["record"]["sales"], 30)
        merged_segment = run("merge_sort", field="sales", group_field="region", group_value="South")
        self.assertEqual(merged_segment.status_code, 200, merged_segment.text)
        self.assertEqual(merged_segment.json()["output"]["rows_sorted"], 2)
        self.assertEqual([item["record"]["sales"] for item in merged_segment.json()["output"]["records"]], [30, 5])

    def test_binary_single_record_lookup_rejects_normalized_duplicate_ids(self):
        upload = self.upload_csv(b"Record ID,value\nA,10\na,20\n")
        self.assertEqual(upload.status_code, 201, upload.text)
        dataset_id = upload.json()["dataset_id"]
        response = self.client.get(
            f"/api/datasets/{dataset_id}/search",
            params={"field_name": "Record ID", "target": "A", "purpose": "locate_one"},
        )
        self.assertEqual(response.status_code, 422)

    def test_every_phase_topic_has_a_working_dataset_workflow(self):
        upload = self.upload_csv(
            b"Row ID,Order ID,region,category,product,sales,cost,profit\n"
            b"1,O-1,North,Furniture,Chair,50,30,20\n"
            b"2,O-2,South,Technology,Router,40,25,15\n"
            b"3,O-3,North,Furniture,Desk,30,20,10\n"
        )
        self.assertEqual(upload.status_code, 201, upload.text)
        dataset_id = upload.json()["dataset_id"]
        def run(topic, **params):
            return self.client.post(f"/api/datasets/{dataset_id}/workflows", json={"topic": topic, **params})

        requests = [
            ("dataset_input", {"item_limit": 2}), ("arrays", {"field": "sales"}), ("strings", {"field": "product"}),
            ("linked_list", {"field": "region", "target": "North"}), ("stack", {"field": "product"}),
            ("queue", {"field": "product"}), ("infix_to_postfix", {"field": "sales", "value_field": "profit", "expression": "x1 + x2"}),
            ("postfix_evaluation", {"field": "sales", "value_field": "profit", "expression": "x1 + x2"}), ("recursion", {"field": "sales"}),
            ("binary_tree", {"field": "sales", "source_field": "product"}),
            ("tree_traversal", {"field": "sales", "source_field": "product", "traversal": "inorder"}),
            ("bst", {"field": "sales", "target": "50"}),
            ("graph", {"source_field": "region", "target_field": "category", "target": "North"}),
            ("bfs", {"source_field": "region", "target_field": "category", "target": "North"}),
            ("trie", {"field": "product", "target": "Ch"}),
            ("directed_graph", {"source_field": "region", "target_field": "category"}),
            ("linear_search", {"field": "region", "target": "North"}),
            ("binary_search", {"field": "Row ID", "target": "2"}),
            ("merge_sort", {"field": "sales"}),
            ("priority_queue", {"field": "sales"}), ("business_analysis", {"field": "sales"}),
            ("knapsack", {"field": "cost", "value_field": "profit", "budget": 50}),
        ]
        for topic, params in requests:
            with self.subTest(topic=topic):
                response = run(topic, **params)
                self.assertEqual(response.status_code, 200, f"{topic}: {response.text}")
                self.assertEqual(response.json()["topic"], topic)

    def test_priority_queue_orders_pending_record_reviews_by_numeric_priority(self):
        client = TestClient(create_app(Settings(max_rows=5)))
        upload = client.post("/api/datasets/upload", files={"file": ("tasks.csv", b"task,urgency\nA,2\nB,8\nC,8\n", "text/csv")})
        dataset_id = upload.json()["dataset_id"]
        response = client.post(
            f"/api/datasets/{dataset_id}/workflows",
            json={"topic": "priority_queue", "field": "urgency", "item_limit": 10},
        )
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()["output"]
        self.assertEqual(result["priority_rule"], "Highest numeric value first; equal values keep source order.")
        self.assertEqual([item["record"]["task"] for item in result["processing_order"]], ["B", "C", "A"])
        self.assertEqual(result["skipped_count"], 0)

    def test_priority_queue_finds_highest_priority_across_full_dataset(self):
        client = TestClient(create_app(Settings(max_rows=5)))
        upload = client.post("/api/datasets/upload", files={"file": ("tasks.csv", b"task,urgency\nA,2\nB,8\nC,80\n", "text/csv")})
        dataset_id = upload.json()["dataset_id"]
        response = client.post(
            f"/api/datasets/{dataset_id}/workflows",
            json={"topic": "priority_queue", "field": "urgency", "item_limit": 1},
        )
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()["output"]
        self.assertEqual(result["queued_count"], 3)
        self.assertEqual(result["returned_count"], 1)
        self.assertEqual(result["processing_order"][0]["record"]["task"], "C")
        self.assertEqual(result["queue_remaining"], 2)

    def test_website_budget_zero_capacity_and_invalid_candidates(self):
        upload = self.upload_csv(b"cost,value\n2,3\n0,5\n1,-1\n")
        dataset_id = upload.json()["dataset_id"]
        url = f"/api/datasets/{dataset_id}/analysis/budget"
        zero_capacity = self.client.post(url, json={"cost_field": "cost", "value_field": "value", "budget": 0, "item_limit": 10})
        self.assertEqual(zero_capacity.status_code, 200, zero_capacity.text)
        self.assertEqual(zero_capacity.json()["total_value"], 5)
        self.assertEqual(zero_capacity.json()["total_cost"], 0)
        self.assertEqual([item["record"]["cost"] for item in zero_capacity.json()["selected_records"]], [0])

        empty_upload = self.upload_csv(b"cost,value\n0,5\n1,-1\n")
        empty_url = f"/api/datasets/{empty_upload.json()['dataset_id']}/analysis/budget"
        empty_candidates = self.client.post(empty_url, json={"cost_field": "cost", "value_field": "value", "budget": 5, "item_limit": 10})
        self.assertEqual(empty_candidates.status_code, 200, empty_candidates.text)
        self.assertEqual(empty_candidates.json()["candidate_count"], 1)
        self.assertEqual(empty_candidates.json()["skipped_count"], 1)
        self.assertEqual(empty_candidates.json()["total_value"], 5)

        invalid_candidates = self.client.post(url, json={"cost_field": "cost", "value_field": "value", "budget": 3, "item_limit": 10})
        self.assertEqual(invalid_candidates.status_code, 200, invalid_candidates.text)
        self.assertEqual(invalid_candidates.json()["candidate_count"], 2)
        self.assertEqual(invalid_candidates.json()["skipped_count"], 1)
        self.assertEqual(invalid_candidates.json()["total_value"], 8)
        self.assertEqual(invalid_candidates.json()["total_cost"], 2)

    def test_dataset_dsa_lab_reports_invalid_inputs_and_missing_dataset(self):
        missing = self.client.post("/api/datasets/missing/workflows", json={"topic": "bst", "field": "amount"})
        self.assertEqual(missing.status_code, 404)
        upload = self.upload_csv(b"source,dest,amount\nA,B,10\n")
        dataset_id = upload.json()["dataset_id"]
        endpoint = f"/api/datasets/{dataset_id}/workflows"
        self.assertEqual(self.client.post(endpoint, json={"topic": "stack", "field": "unknown"}).status_code, 422)
        self.assertEqual(self.client.post(endpoint, json={"topic": "graph", "source_field": "source", "target_field": "source"}).status_code, 422)
        self.assertEqual(self.client.post(endpoint, json={"topic": "bst", "field": "amount", "target": "not-a-number"}).status_code, 422)
        self.assertEqual(self.client.post(endpoint, json={"topic": "unsupported", "field": "amount"}).status_code, 422)
        invalid_start = self.client.post(endpoint, json={"topic": "bfs", "source_field": "source", "target_field": "dest", "target": "Z"})
        self.assertEqual(invalid_start.status_code, 422)
        invalid_dp = self.client.post(f"/api/datasets/{dataset_id}/analysis/budget", json={"cost_field": "amount", "value_field": "unknown", "budget": 2})
        self.assertEqual(invalid_dp.status_code, 422)


if __name__ == "__main__":
    unittest.main()

