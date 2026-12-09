"""Contract checks for the hand-built search preparation and FIFO queue."""

import unittest

from binary_search import binary_search, sort_for_binary_search
from intellibiz_queue import Queue


class SearchQueueContractTests(unittest.TestCase):
    def test_hand_merge_sort_prepares_text_and_numeric_search(self):
        rows = [{"Order ID": "C"}, {"Order ID": "A"}, {"Order ID": "B"}]
        ordered = sort_for_binary_search(rows, "Order ID")
        self.assertEqual([row["Order ID"] for row in ordered], ["A", "B", "C"])
        self.assertEqual(binary_search(ordered, "B", "Order ID")["Order ID"], "B")

        numeric = sort_for_binary_search([{"v": 8}, {"v": 2}, {"v": 5}], "v")
        self.assertEqual([row["v"] for row in numeric], [2, 5, 8])

    def test_binary_search_rejects_unsorted_and_mixed_values(self):
        with self.assertRaisesRegex(ValueError, "must be sorted"):
            binary_search([{"v": 2}, {"v": 1}], 1, "v")
        with self.assertRaisesRegex(ValueError, "consistently ordered"):
            sort_for_binary_search([{"v": 1}, {"v": "two"}], "v")

    def test_boolean_values_match_text_search_targets(self):
        rows = [{"active": True}, {"active": False}]
        ordered = sort_for_binary_search(rows, "active")
        self.assertEqual(binary_search(ordered, "true", "active")["active"], True)

        from linear_search import linear_search
        self.assertEqual(linear_search(rows, "false", "active")["active"], False)

    def test_queue_fifo_front_size_and_empty_edges(self):
        queue = Queue()
        self.assertTrue(queue.is_empty())
        self.assertIsNone(queue.front())
        self.assertIsNone(queue.dequeue())
        for item in range(100):
            queue.enqueue(item)
        self.assertEqual(len(queue), 100)
        self.assertEqual(queue.front(), 0)
        self.assertEqual([queue.dequeue() for _ in range(100)], list(range(100)))
        self.assertEqual(len(queue), 0)
        self.assertTrue(queue.is_empty())


if __name__ == "__main__":
    unittest.main()
