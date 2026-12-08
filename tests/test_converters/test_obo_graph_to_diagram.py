import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from oaklib.datamodels.obograph import Edge, Graph, Node
from oaklib.io.obograph_writer import write_graph


class TestOboGraphToDiagram(unittest.TestCase):
    def test_quoted_labels_and_unlisted_endpoints(self):
        graph = Graph(
            id="test",
            nodes=[Node(id="X:1", lbl='Quoted "name" #tag and ${label}')],
            edges=[Edge(sub="X:1", obj="X:2", pred="X:related|to")],
        )
        with TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "graph.txt"
            write_graph(graph, path, format="mermaid")
            self.assertEqual(
                'flowchart BT\n    n0["Quoted #34;name#34; #35;tag and ${label}"]\n'
                '    n1["X:2"]\n    n0 -->|"X:related#124;to"| n1\n',
                path.read_text(encoding="utf-8"),
            )
            write_graph(graph, path, format="d2")
            self.assertEqual(
                'direction: up\nn0: "Quoted \\"name\\" #tag and \\${label}"\n'
                'n1: "X:2"\nn0 -> n1: "X:related|to"\n',
                path.read_text(encoding="utf-8"),
            )
