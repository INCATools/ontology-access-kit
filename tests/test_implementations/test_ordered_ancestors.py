import unittest
from typing import cast
from unittest.mock import Mock

from oaklib.datamodels.obograph import Edge, Graph
from oaklib.interfaces.obograph_interface import GraphTraversalMethod, OboGraphInterface


class TestOrderedAncestors(unittest.TestCase):
    def setUp(self):
        self.adapter = Mock(spec=OboGraphInterface)

    def test_diamond_with_shortcut_yields_children_before_parents(self):
        self.adapter.ancestor_graph.return_value = Graph(id="T:GRAPH", edges=[
            Edge(sub="T:LEAF", pred="is_a", obj="T:ROOT"),
            Edge(sub="T:LEAF", pred="is_a", obj="T:Z"),
            Edge(sub="T:LEAF", pred="is_a", obj="T:A"),
            Edge(sub="T:Z", pred="is_a", obj="T:ROOT"),
            Edge(sub="T:A", pred="is_a", obj="T:ROOT"),
        ])
        self.assertEqual(
            list(OboGraphInterface.ancestors(cast(OboGraphInterface, self.adapter), "T:LEAF")),
            ["T:LEAF", "T:A", "T:Z", "T:ROOT"],
        )
        self.assertEqual(
            list(OboGraphInterface.ancestors(
                cast(OboGraphInterface, self.adapter), ["T:LEAF", "T:ROOT"],
                reflexive=False, method=GraphTraversalMethod.HOP,
            )),
            ["T:A", "T:Z"],
        )

    def test_cycle_yields_every_node_once(self):
        self.adapter.ancestor_graph.return_value = Graph(id="T:GRAPH", edges=[
            Edge(sub="T:LEAF", pred="is_a", obj="T:A"),
            Edge(sub="T:A", pred="is_a", obj="T:B"),
            Edge(sub="T:B", pred="is_a", obj="T:A"),
        ])
        self.assertEqual(
            list(OboGraphInterface.ancestors(cast(OboGraphInterface, self.adapter), "T:LEAF")),
            ["T:LEAF", "T:A", "T:B"],
        )
