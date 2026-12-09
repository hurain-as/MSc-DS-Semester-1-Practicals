import unittest

from graph import Graph


class GraphAlgorithmTests(unittest.TestCase):
    def test_directed_and_undirected_adjacency_semantics(self):
        directed = Graph(directed=True)
        directed.add_edge("source", "target")
        directed.add_edge("source", "target")
        self.assertEqual(directed.graph, {"source": ["target"], "target": []})
        self.assertEqual(directed.bfs("target"), ["target"])

        undirected = Graph()
        undirected.add_edge("source", "target")
        undirected.add_edge("source", "target")
        self.assertEqual(undirected.graph, {"source": ["target"], "target": ["source"]})


if __name__ == "__main__":
    unittest.main()
