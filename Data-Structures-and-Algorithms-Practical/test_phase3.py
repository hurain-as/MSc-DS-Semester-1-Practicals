from contextlib import redirect_stdout
from io import StringIO
import subprocess
import sys
import random
import unittest
from unittest.mock import patch

from data import business_data
from heap import BusinessPriorityQueue
from linear_search import linear_search
from binary_search import binary_search
from phase3 import run_binary_search_demo
from sorting import merge_sort_records, quick_sort_records
from main import GRAPHICAL_TOPICS, LEGACY_TOPICS, print_legacy_menu
from stack import infix_to_postfix
from trie import PrefixTrie
from string_algorithms import normalize_headers


class Phase3Tests(unittest.TestCase):
    def test_quick_sort_uses_selected_real_numeric_pivot(self):
        records = [{"Sales": value} for value in [10, 30, 20, 50, 40]]
        trace = []
        ranked = quick_sort_records(
            records, "Sales", pivot_value=30,
            trace=lambda state, low, high, index, equal_start, pivot: trace.append(pivot),
        )
        self.assertEqual([row["Sales"] for row in ranked], [10, 20, 30, 40, 50])
        self.assertEqual(trace[0], 30)
        with self.assertRaises(ValueError):
            quick_sort_records(records, "Sales", pivot_value=99)

    def test_trie_prefix_search_casefolding_duplicates_empty_prefix_and_limits(self):
        trie = PrefixTrie()
        self.assertTrue(trie.insert("Northwest"))
        self.assertTrue(trie.insert("North"))
        self.assertFalse(trie.insert("NORTH"))
        self.assertTrue(trie.insert("South"))
        self.assertEqual(trie.search("no"), ["North", "Northwest"])
        self.assertEqual(trie.search(""), ["North", "Northwest", "South"])
        self.assertEqual(trie.search("x"), [])
        self.assertEqual(trie.search("n", 1), ["North"])
        with self.assertRaises(ValueError):
            trie.search("n", 0)

    def test_header_normalization_is_stable_and_preserves_original_labels(self):
        names, originals = normalize_headers(["Name", " name ", "", "NAME (2)", "Name"])
        self.assertEqual(names, ["Name", "name (2)", "Column 3", "NAME (2) (2)", "Name (3)"])
        self.assertEqual(originals["name (2)"], " name ")
        self.assertEqual(originals["Column 3"], "")

    def test_linear_search_existing_target(self):
        records = [
            {"Order ID": "A-100", "Product Name": "Laptop", "Sales": 100},
            {"Order ID": "A-101", "Product Name": "Mouse", "Sales": 20},
            {"Order ID": "A-102", "Product Name": "Keyboard", "Sales": 40},
        ]
        self.assertEqual(linear_search(records, "A-101", "Order ID")["Order ID"], "A-101")

    def test_text_search_uses_unicode_casefold_and_whitespace_normalization(self):
        records = [{"label": "  Straße  "}, {"label": "Other"}]
        self.assertEqual(linear_search(records, "STRASSE", "label")["label"], "  Straße  ")

    def test_linear_search_missing_target(self):
        records = [{"Order ID": "A-100", "Product Name": "Laptop", "Sales": 100}]
        self.assertIsNone(linear_search(records, "A-999", "Order ID"))

    def test_binary_search_sorted_input(self):
        records = [
            {"Order ID": "A-100", "Sales": 10},
            {"Order ID": "A-101", "Sales": 20},
            {"Order ID": "A-102", "Sales": 30},
            {"Order ID": "A-103", "Sales": 40},
        ]
        result = binary_search(records, 30, "Sales")
        self.assertEqual(result["Order ID"], "A-102")

    def test_binary_search_missing_target(self):
        records = [
            {"Order ID": "A-100", "Sales": 10},
            {"Order ID": "A-101", "Sales": 20},
        ]
        self.assertIsNone(binary_search(records, 25, "Sales"))

    def test_merge_sort_orders_records(self):
        records = [
            {"Order ID": "A-2", "Sales": 50},
            {"Order ID": "A-1", "Sales": 10},
            {"Order ID": "A-3", "Sales": 30},
        ]
        sorted_records = merge_sort_records(records, "Sales")
        sales_values = [float(record["Sales"]) for record in sorted_records]
        self.assertEqual(sales_values, [10.0, 30.0, 50.0])

    def test_quick_sort_orders_records(self):
        records = [
            {"Order ID": "A-4", "Sales": 90},
            {"Order ID": "A-2", "Sales": 10},
            {"Order ID": "A-3", "Sales": 50},
            {"Order ID": "A-1", "Sales": 30},
        ]
        sorted_records = quick_sort_records(records, "Sales")
        sales_values = [float(record["Sales"]) for record in sorted_records]
        self.assertEqual(sales_values, [10.0, 30.0, 50.0, 90.0])

    def test_sorting_preserves_fields_and_handles_empty_data(self):
        self.assertEqual(merge_sort_records([], "Sales"), [])
        self.assertEqual(quick_sort_records([], "Sales"), [])
        self.assertEqual(merge_sort_records([{"Order ID": "A-1", "Sales": 15, "Profit": 5}], "Sales")[0]["Profit"], 5)

    def test_heap_operations(self):
        heap = BusinessPriorityQueue([
            {"Order ID": "A-1", "Sales": 40},
            {"Order ID": "A-2", "Sales": 70},
            {"Order ID": "A-3", "Sales": 55},
        ])
        self.assertEqual(heap.peek()["Order ID"], "A-2")
        self.assertEqual(heap.pop()["Order ID"], "A-2")
        self.assertTrue(heap.is_valid_heap())

    def test_duplicate_values_are_handled(self):
        records = [
            {"Order ID": "A-1", "Sales": 50},
            {"Order ID": "A-2", "Sales": 50},
            {"Order ID": "A-3", "Sales": 70},
        ]
        sorted_records = merge_sort_records(records, "Sales")
        self.assertEqual([record["Sales"] for record in sorted_records], [50, 50, 70])

    def test_quick_sort_handles_negative_and_duplicate_values(self):
        records = [
            {"Order ID": "A-1", "Sales": -10},
            {"Order ID": "A-2", "Sales": 3},
            {"Order ID": "A-3", "Sales": -2},
            {"Order ID": "A-4", "Sales": 0},
            {"Order ID": "A-5", "Sales": -10},
        ]
        sorted_records = quick_sort_records(records, "Sales")
        self.assertEqual([record["Sales"] for record in sorted_records], [-10, -10, -2, 0, 3])

    def test_quick_sort_matches_reference_for_random_and_reverse_orders(self):
        randomizer = random.Random(719)
        values = [randomizer.randint(-20, 20) for _ in range(250)]
        records = [{"value": value, "position": index} for index, value in enumerate(values)]
        for reverse in (False, True):
            with self.subTest(reverse=reverse):
                result = quick_sort_records(records, "value", reverse=reverse)
                self.assertEqual(
                    [record["value"] for record in result],
                    sorted(values, reverse=reverse),
                )
        self.assertEqual([record["position"] for record in records], list(range(250)))

    def test_quick_sort_handles_the_full_active_dataset(self):
        original = [dict(record) for record in business_data]
        result = quick_sort_records(business_data, "Quantity")
        quantities = [float(record["Quantity"]) for record in result]
        self.assertEqual(len(result), len(business_data))
        self.assertEqual(quantities, sorted(quantities))
        self.assertEqual(business_data, original)

    def test_heap_top_k_keeps_highest_priority_records_first(self):
        heap = BusinessPriorityQueue([
            {"Order ID": "A-1", "Sales": 5},
            {"Order ID": "A-2", "Sales": 10},
            {"Order ID": "A-3", "Sales": 7},
            {"Order ID": "A-4", "Sales": 10},
        ])
        top_three = [record["Sales"] for record in heap.top_k(3)]
        self.assertEqual(top_three, [10, 10, 7])

    def test_heap_top_k_is_stable_for_equal_priorities_and_does_not_mutate_heap(self):
        heap = BusinessPriorityQueue([
            {"Order ID": "A-1", "Sales": 10},
            {"Order ID": "A-2", "Sales": 10},
            {"Order ID": "A-3", "Sales": 10},
        ])
        before = [record["Order ID"] for record in heap.heap_array()]
        self.assertEqual([row["Order ID"] for row in heap.top_k(2)], ["A-1", "A-2"])
        self.assertEqual([record["Order ID"] for record in heap.heap_array()], before)
        self.assertEqual([heap.pop()["Order ID"] for _ in range(3)], ["A-1", "A-2", "A-3"])

    def test_search_traces_match_algorithm_comparisons(self):
        records = [{"value": value} for value in [2, 4, 6, 8, 10]]
        linear_steps = []
        result, comparisons = linear_search(
            records,
            8,
            "value",
            return_stats=True,
            trace=lambda *step: linear_steps.append(step),
        )
        self.assertEqual(result["value"], 8)
        self.assertEqual(comparisons, len(linear_steps))
        self.assertEqual([step[0] for step in linear_steps], [0, 1, 2, 3])

        binary_steps = []
        result, comparisons = binary_search(
            records,
            8,
            "value",
            return_stats=True,
            trace=lambda *step: binary_steps.append(step),
        )
        self.assertEqual(result["value"], 8)
        self.assertEqual(comparisons, len(binary_steps))
        self.assertEqual(binary_steps[-1][2], 3)

    def test_sort_traces_end_at_the_returned_sorted_result(self):
        records = [
            {"Order ID": "A-2", "Sales": 50},
            {"Order ID": "A-1", "Sales": 10},
            {"Order ID": "A-3", "Sales": 30},
        ]
        merge_steps = []
        merged = merge_sort_records(
            records,
            "Sales",
            trace=lambda state, start, end: merge_steps.append(state),
        )
        self.assertEqual(merge_steps[-1], merged)

        quick_steps = []
        quick_sorted = quick_sort_records(
            records,
            "Sales",
            trace=lambda state, low, high, index, pointer, pivot: quick_steps.append(state),
        )
        self.assertEqual(quick_steps[-1], quick_sorted)

    def test_expression_trace_uses_the_real_operator_stack(self):
        steps = []
        postfix = infix_to_postfix(
            "A + B * C",
            trace=lambda token, action, stack, output: steps.append(
                (token, action, stack, output)
            ),
        )
        self.assertEqual(postfix, "A B C * +")
        self.assertEqual(steps[-1][3], ["A", "B", "C", "*", "+"])
        self.assertTrue(any(step[1] == "push operator *" for step in steps))

    def test_recursive_count_trace_matches_the_actual_count(self):
        from linked_list import LinkedList

        linked_list = LinkedList()
        for value in range(4):
            linked_list.append(value)
        steps = []
        count = linked_list.count_recursive(
            linked_list.head,
            trace=lambda node, depth, action, result: steps.append(
                (node, depth, action, result)
            ),
        )
        self.assertEqual(count, 4)
        self.assertEqual(steps[-1][3], 4)
        self.assertEqual(sum(1 for step in steps if step[2] == "call"), 5)

    def test_every_terminal_topic_has_an_existing_graphical_route(self):
        self.assertEqual(set(LEGACY_TOPICS), set(GRAPHICAL_TOPICS))
        expected_routes = {
            "1": 1, "2": 2, "3": 5, "4": 5, "5": 3, "6": 4,
            "7": 7, "8": 8, "9": 9, "10": 10, "11": 11,
            "12": 12, "13": 13, "14": 15, "15": 16, "16": 17,
            "18": 20, "19": 30, "20": 6,
            "23": 31, "24": 22,
        }
        self.assertEqual(
            {choice: route[0] for choice, route in GRAPHICAL_TOPICS.items()},
            expected_routes,
        )
        from dsa_visualizer.main import menu_buttons
        visible_choices = {
            int(button.label.split(".", 1)[0])
            for button, action in menu_buttons()
            if action != "exit"
        }
        self.assertTrue(set(expected_routes.values()) <= visible_choices)
        self.assertEqual(set(LEGACY_TOPICS).intersection({"22", "25"}), set())
        menu_output = StringIO()
        with redirect_stdout(menu_output):
            print_legacy_menu()
        for phase in ("PHASE 1", "PHASE 2", "PHASE 3", "PHASE 4"):
            self.assertIn(phase, menu_output.getvalue())
        self.assertIn("24. Dynamic Programming - 0/1 Knapsack", menu_output.getvalue())
        self.assertNotIn("Greedy", menu_output.getvalue())
        self.assertNotIn("Subset Sum", menu_output.getvalue())
        for choice in LEGACY_TOPICS:
            self.assertIn(f"{choice}. ", menu_output.getvalue())

    def test_business_analysis_combines_full_ranking_priority_review_and_metrics(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from phase3 import run_business_analysis_demo

        output = StringIO()
        with redirect_stdout(output):
            run_business_analysis_demo()
        rendered = output.getvalue()
        self.assertIn("Merge Sort", rendered)
        self.assertIn("priority queue", rendered.lower())
        self.assertIn("Mean Sales", rendered)
        self.assertIn("Mean Profit", rendered)
        self.assertIn("overlap", rendered.lower())

    def test_priority_queue_console_demo_processes_real_rows_by_selected_priority(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from unittest.mock import patch
        from phase3 import run_priority_queue_demo

        output = StringIO()
        with patch("builtins.input", return_value=""), redirect_stdout(output):
            options = run_priority_queue_demo()
        rendered = output.getvalue()
        self.assertEqual(options, {"field_name": "Profit"})
        self.assertIn("actual transaction rows", rendered)
        self.assertIn("higher Profit", rendered)
        self.assertIn("Remaining records in the review queue", rendered)

    def test_original_dataset_is_not_mutated(self):
        original_snapshot = [dict(record) for record in business_data[:5]]
        sorted_records = quick_sort_records(business_data[:5], "Sales")
        self.assertEqual(business_data[0]["Order ID"], original_snapshot[0]["Order ID"])
        self.assertNotEqual(sorted_records, business_data[:5])

    def test_main_starts_correctly(self):
        completed = subprocess.run(
            [sys.executable, "main.py"],
            input="0\n",
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        self.assertIn("INTELLIBIZ - BUSINESS DATA ANALYSIS PLATFORM", completed.stdout)
        self.assertEqual(completed.returncode, 0)

    def test_binary_search_demo_skips_empty_target(self):
        output = StringIO()
        with patch("builtins.input", side_effect=["", ""]), redirect_stdout(output):
            run_binary_search_demo()
        self.assertIn("Search skipped; enter a non-empty search value.", output.getvalue())


if __name__ == "__main__":
    unittest.main()
