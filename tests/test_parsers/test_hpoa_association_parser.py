import io
import logging
import unittest

from oaklib.datamodels.association import (
    Association,
    NegatedAssociation,
    ParserConfiguration,
)
from oaklib.parsers import HPOA
from oaklib.parsers.association_parser_factory import get_association_parser
from tests import INPUT_DIR

HPOA_INPUT = INPUT_DIR / "test.hpoa.tsv"


class HpoaAssociationParserTest(unittest.TestCase):
    """Tests parsing of hpoa formats."""

    def test_parser(self):
        """Tests parsing associations."""
        parser = get_association_parser(HPOA)
        with open(HPOA_INPUT) as file:
            assocs = list(parser.parse(file))
            for association in assocs:
                logging.info(association)
            self.assertIn(
                Association(
                    subject="DECIPHER:1",
                    subject_label="Wolf-Hirschhorn syndrome",
                    predicate=None,
                    object="HP:0000252",
                    property_values=[],
                ),
                assocs,
            )

    def test_negated_qualifier(self):
        """Rows qualified with NOT must not be reported as positive associations."""
        parser = get_association_parser(HPOA)
        rows = [
            ["database_id", "disease_name", "qualifier", "hpo_id"],
            ["ORPHA:1401", "CHAND syndrome", "", "HP:0200160"],
            ["ORPHA:1401", "CHAND syndrome", "NOT", "HP:0001270"],
        ]
        text = "#description: example\n" + "".join("\t".join(row) + "\n" for row in rows)

        def parse(configuration=None):
            return [
                (type(a), a.subject, a.predicate, a.object, bool(a.negated))
                for a in parser.parse(io.StringIO(text), configuration=configuration)
            ]

        positive = (Association, "ORPHA:1401", None, "HP:0200160", False)
        negative = (NegatedAssociation, "ORPHA:1401", None, "HP:0001270", True)
        self.assertEqual([positive], parse())
        self.assertEqual(
            [positive, negative],
            parse(ParserConfiguration(preserve_negated_associations=True)),
        )
