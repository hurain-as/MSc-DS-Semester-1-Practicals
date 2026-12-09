import unittest
from unittest.mock import patch

from binary_tree import BinaryTree
from bst import BinarySearchTree
from data import business_data
from dataset_input import inspect_dataset_input
from graph import Graph
from intellibiz_queue import Queue
from linked_list import LinkedList
from main import run_dataset_input_demo, run_legacy_menu, run_recursion
from optimization import dataset_knapsack, knapsack_trace
from sorting import SortValidationError, quick_sort_records
from stack import Stack, evaluate_expression, evaluate_postfix, infix_to_postfix


class Phase1Phase2Phase4Tests(unittest.TestCase):
    def test_dataset_knapsack_runs_at_the_full_supported_budget_and_row_limit(self):
        rows = [{"Sales": 10, "Profit": 2, "id": index} for index in range(100)]
        result = dataset_knapsack(rows, "Sales", "Profit", 1000, 100)
        self.assertEqual(result["candidate_count"], 100)
        self.assertEqual(result["selected_count"], 100)
        self.assertEqual(result["total_cost"], 1000)
        self.assertEqual(result["total_value"], 200)
        self.assertEqual(len({row["source_index"] for row in result["selected_records"]}), 100)

    def test_bst_range_query_returns_each_matching_record_once(self):
        tree = BinarySearchTree("Sales")
        records = [{"Sales": value, "id": str(index)} for index, value in enumerate((40, 20, 30, 60, 50, 70, 30))]
        for record in records:
            tree.insert(record)
        result = tree.range_query(30, 60)
        self.assertEqual([record["Sales"] for record in result], [30, 30, 40, 50, 60])
        expected = sorted((record for record in records if 30 <= record["Sales"] <= 60), key=lambda record: record["Sales"])
        self.assertEqual([record["id"] for record in result], [record["id"] for record in expected])

    def test_dynamic_programming_knapsack_trace_and_validation(self):
        result = knapsack_trace([
            {"name": "A", "weight": 2, "value": 3},
            {"name": "B", "weight": 3, "value": 4},
            {"name": "C", "weight": 4, "value": 5},
        ], 5)
        self.assertEqual(result["value"], 7)
        self.assertEqual([item["name"] for item in result["items"]], ["A", "B"])
        self.assertEqual(len(result["steps"]), 3 * 6)
        with self.assertRaises(ValueError):
            knapsack_trace([{"weight": 0, "value": 1}], 5)


    def test_dataset_input_terminal_demo_reports_actual_file_schema_and_records(self):
        from contextlib import redirect_stdout
        from io import StringIO

        summary = inspect_dataset_input()
        output = StringIO()
        with redirect_stdout(output):
            result = run_dataset_input_demo()
        self.assertEqual(result, {})
        self.assertEqual(summary["record_count"], len(business_data))
        self.assertEqual(summary["column_count"], len(business_data[0]))
        self.assertIn(summary["filename"], output.getvalue())
        self.assertIn("Columns detected from the header", output.getvalue())
        self.assertIn(str(business_data[0]["Order ID"]), output.getvalue())

    def test_dataset_input_has_a_terminal_menu_route_and_launches_its_graphical_route(self):
        from contextlib import redirect_stdout
        from io import StringIO

        output = StringIO()
        with patch("builtins.input", side_effect=["23", "", "0"]), \
                patch("main.launch_graphical_demonstration") as launch_visual, \
                redirect_stdout(output):
            run_legacy_menu()
        self.assertIn("23. Dataset Input and Handling", output.getvalue())
        launch_visual.assert_called_once_with("23", {})

    def test_dataset_is_loaded_from_the_project_data_path(self):
        self.assertTrue(business_data)
        self.assertTrue(all("Order ID" in record for record in business_data))

    def test_iterative_recursive_demo_benchmarks_same_actual_record_sample(self):
        from contextlib import redirect_stdout
        from io import StringIO

        sample = [{"value": index} for index in range(8)]
        output = StringIO()
        with patch("main.business_data", sample), redirect_stdout(output):
            run_recursion()
        rendered = output.getvalue()
        self.assertIn("Records compared in each run: 8", rendered)
        self.assertIn("Iterative median", rendered)
        self.assertIn("Recursive median", rendered)
        self.assertIn("Counts match: 8 == 8", rendered)

    def test_linked_list_append_search_and_delete_preserve_head_tail(self):
        linked_list = LinkedList()
        self.assertFalse(linked_list.delete("missing"))
        self.assertEqual(linked_list.count_iterative(), 0)
        linked_list.append({"id": "first"})
        linked_list.append({"id": "middle"})
        linked_list.append({"id": "last"})
        linked_list.append({"id": "middle"})
        self.assertEqual(linked_list.search("middle", "id")["id"], "middle")
        self.assertEqual(len(linked_list.search_all("middle", "id")), 2)
        self.assertTrue(linked_list.delete("first", "id"))
        self.assertTrue(linked_list.delete("last", "id"))
        linked_list.append({"id": "new tail"})
        self.assertEqual(linked_list.tail.data["id"], "new tail")
        self.assertEqual(linked_list.count_iterative(), 3)

    def test_stack_and_queue_obey_lifo_fifo_and_empty_contracts(self):
        stack = Stack()
        self.assertTrue(stack.is_empty())
        self.assertIsNone(stack.pop())
        stack.push("first")
        stack.push("last")
        self.assertEqual(stack.peek(), "last")
        self.assertEqual([stack.pop(), stack.pop(), stack.pop()], ["last", "first", None])

        queue = Queue()
        self.assertTrue(queue.is_empty())
        self.assertIsNone(queue.dequeue())
        queue.enqueue("first")
        queue.enqueue("last")
        self.assertEqual(queue.front(), "first")
        self.assertEqual([queue.dequeue(), queue.dequeue(), queue.dequeue()], ["first", "last", None])

    def test_infix_conversion_handles_associativity_parentheses_and_errors(self):
        self.assertEqual(infix_to_postfix("A - B - C"), "A B - C -")
        self.assertEqual(infix_to_postfix("2 ^ 3 ^ 2"), "2 3 2 ^ ^")
        self.assertEqual(infix_to_postfix("(2 + 3) * 4"), "2 3 + 4 *")
        for expression in ("", "2 +", "(2 + 3", "2 3", "2 * / 3"):
            with self.subTest(expression=expression):
                with self.assertRaises(ValueError):
                    infix_to_postfix(expression)

    def test_expression_evaluation_uses_operator_precedence_and_trace(self):
        steps = []
        result = evaluate_expression(
            "2 + 3 * 4",
            trace=lambda token, action, stack: steps.append(
                (token, action, stack)
            ),
        )
        self.assertEqual(result, 14)
        self.assertEqual(steps[-1][2], [14.0])

    def test_expression_evaluation_handles_unary_power_and_variables(self):
        self.assertEqual(evaluate_expression("-2^2"), -4)
        self.assertEqual(evaluate_expression("2^-2"), 0.25)
        self.assertEqual(evaluate_expression("price * 2", {"price": 3}), 6)

    def test_postfix_evaluator_rejects_malformed_and_non_finite_operations(self):
        for expression in ("", "1 +", "1 2", "1 0 /", "2 10000 ^"):
            with self.subTest(expression=expression):
                with self.assertRaises(ValueError):
                    evaluate_postfix(expression)
        with self.assertRaisesRegex(ValueError, "variable"):
            evaluate_expression("unknown + 1")

    def test_depth_first_search_handles_cycles_isolates_and_trace(self):
        graph = Graph()
        for vertex in ("A", "B", "C", "D", "isolated"):
            graph.add_vertex(vertex)
        graph.add_edge("A", "B")
        graph.add_edge("A", "C")
        graph.add_edge("B", "D")
        graph.add_edge("D", "A")
        graph.add_edge("A", "B")
        steps = []
        order = graph.dfs(
            "A",
            trace=lambda action, vertex, stack, visited: steps.append(
                (action, vertex, stack, visited)
            ),
        )
        self.assertEqual(order, ["A", "B", "D", "C"])
        self.assertEqual(graph.dfs("isolated"), ["isolated"])
        self.assertEqual(graph.dfs("missing"), [])
        self.assertIn("backtrack", [step[0] for step in steps])
        self.assertEqual(steps[-1][2], ())
        self.assertEqual(steps[-1][3], frozenset(order))

    def test_binary_tree_construction_and_traversals(self):
        records = [{"value": value} for value in "ABCDE"]
        tree = BinaryTree()
        tree.create_tree(records)
        self.assertEqual(tree.node_count, 5)
        self.assertEqual([item["value"] for item in tree.preorder(tree.root)], list("ABDEC"))
        self.assertEqual([item["value"] for item in tree.inorder(tree.root)], list("DBEAC"))
        self.assertEqual([item["value"] for item in tree.postorder(tree.root)], list("DEBCA"))
        tree.create_tree([])
        self.assertIsNone(tree.root)
        self.assertEqual(tree.node_count, 0)
        self.assertEqual(tree.inorder(tree.root), [])

    def test_bst_handles_duplicates_order_and_invalid_values(self):
        bst = BinarySearchTree()
        records = [
            {"Sales": 20, "id": "root"},
            {"Sales": 10, "id": "left"},
            {"Sales": 10, "id": "duplicate"},
            {"Sales": 30, "id": "right"},
        ]
        for record in records:
            bst.insert(record)
        self.assertEqual([item["Sales"] for item in bst.inorder()], [10, 10, 20, 30])
        self.assertIsNotNone(bst.search(10))
        self.assertIsNone(bst.search(15))
        with self.assertRaises(ValueError):
            bst.insert({"Sales": float("nan")})
        with self.assertRaises(ValueError):
            bst.search("not numeric")

    def test_bst_accepts_a_dataset_selected_key_field(self):
        bst = BinarySearchTree("profit")
        for record in ({"profit": 30}, {"profit": -5}, {"profit": 12}):
            bst.insert(record)
        self.assertEqual([item["profit"] for item in bst.inorder()], [-5, 12, 30])
        self.assertEqual(bst.search(12)["profit"], 12)

    def test_breadth_first_search_handles_cycles_disconnected_and_missing_start(self):
        graph = Graph()
        graph.add_edge("A", "B")
        graph.add_edge("A", "C")
        graph.add_edge("B", "D")
        graph.add_vertex("isolated")
        self.assertEqual(graph.bfs("A"), ["A", "B", "C", "D"])
        self.assertEqual(graph.bfs("isolated"), ["isolated"])
        self.assertEqual(graph.bfs("missing"), [])


    def test_quick_sort_handles_sorted_duplicate_and_single_invalid_input(self):
        records = [{"value": value} for value in range(1500)]
        self.assertEqual(
            [record["value"] for record in quick_sort_records(records, "value")],
            list(range(1500)),
        )
        self.assertEqual(
            [record["value"] for record in quick_sort_records(
                [{"value": 2} for _ in range(1500)], "value"
            )],
            [2] * 1500,
        )
        with self.assertRaises(SortValidationError):
            quick_sort_records([{"value": None}], "value")


if __name__ == "__main__":
    unittest.main()
