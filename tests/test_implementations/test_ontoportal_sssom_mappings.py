import unittest
from unittest import mock

from oaklib.implementations.ontoportal.bioportal_implementation import (
    BioPortalImplementation,
)


class TestOntoPortalSssomMappings(unittest.TestCase):
    """
    Tests sssom_mappings on a collection of CURIEs, without network access.
    """

    def setUp(self) -> None:
        # bypass __init__, which creates an API client
        self.impl = BioPortalImplementation.__new__(BioPortalImplementation)
        self.impl._get_ontology_and_uri_from_id = lambda curie: (
            "ONT",
            f"http://example.org/{curie}",
        )
        response = mock.Mock(status_code=200)
        response.json.return_value = [{"id": 1}]
        self.impl._get_response = mock.Mock(return_value=response)
        self.impl.result_to_mapping = lambda result: f"mapping-{result['id']}"

    def test_single_curie(self):
        self.assertEqual(["mapping-1"], list(self.impl.sssom_mappings("X:1")))

    def test_list_of_curies(self):
        # this used to raise AttributeError: module 'collections' has no attribute 'Iterable'
        mappings = list(self.impl.sssom_mappings(["X:1", "X:2"]))
        self.assertEqual(2, self.impl._get_response.call_count)
        self.assertEqual(["mapping-1", "mapping-1"], mappings)

    def test_generator_of_curies(self):
        mappings = list(self.impl.sssom_mappings(c for c in ["X:1", "X:2"]))
        self.assertEqual(2, self.impl._get_response.call_count)
        self.assertEqual(2, len(mappings))

    def test_invalid_curies(self):
        with self.assertRaises(ValueError):
            list(self.impl.sssom_mappings(42))
