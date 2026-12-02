"""Tests for the Gilda annotator."""

import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from oaklib.datamodels.text_annotator import TextAnnotationConfiguration
from oaklib.implementations import GildaImplementation
from tests import CELL_CORTEX

try:
    import gilda  # noqa: F401

    HAS_GILDA = True
except ImportError:
    HAS_GILDA = False


class TestGildaResultFormats(unittest.TestCase):
    def test_gilda_annotate_supports_both_result_formats(self):
        implementation = GildaImplementation.__new__(GildaImplementation)
        implementation.grounder = None
        text = "before cortex after"
        best_match = SimpleNamespace(
            term=SimpleNamespace(get_curie=lambda: "TEST:1", entry_name="Cortex")
        )
        weaker_match = SimpleNamespace(
            term=SimpleNamespace(get_curie=lambda: "TEST:2", entry_name="Other")
        )
        for annotation in (
            ("cortex", best_match, 7, 13),
            SimpleNamespace(text="cortex", matches=[best_match, weaker_match], start=7, end=13),
        ):
            ner = SimpleNamespace(annotate=lambda text, grounder: [annotation])
            with patch.dict(sys.modules, {"gilda.ner": ner}):
                result, = implementation._gilda_annotate(text)
            assert result.subject_label == "cortex"
            assert (result.subject_start, result.subject_end) == (7, 13)
            assert (result.object_id, result.object_label) == ("TEST:1", "Cortex")
            assert not result.matches_whole_text


@unittest.skipUnless(HAS_GILDA, "requires Gilda")
class TestGilda(unittest.TestCase):
    """Tests for the Gilda annotator."""

    def setUp(self) -> None:
        """Set up the test case with a Gilda ontology interface."""
        self.ontology_interface = GildaImplementation()

    def test_text_annotator(self):
        """Test the annotation works."""
        results_1 = list(
            self.ontology_interface.annotate_text(
                "cell cortex", configuration=TextAnnotationConfiguration(matches_whole_text=True)
            )
        )
        self.assertTrue(r.object_id == CELL_CORTEX for r in results_1)

        long_text = "this is a long description about the cell cortex"
        results_2 = list(
            self.ontology_interface.annotate_text(
                long_text, configuration=TextAnnotationConfiguration(matches_whole_text=True)
            )
        )
        self.assertEqual(0, len(results_2))

        results_3 = list(
            self.ontology_interface.annotate_text(
                long_text,
                configuration=TextAnnotationConfiguration(matches_whole_text=False),
            )
        )
        self.assertTrue(r.object_id == CELL_CORTEX for r in results_3)
