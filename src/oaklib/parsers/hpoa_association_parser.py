"""Parser for GAF association formats"""

from dataclasses import dataclass, field
from typing import List, Union

from oaklib.datamodels.association import Association, NegatedAssociation
from oaklib.parsers.parser_base import ColumnReference
from oaklib.parsers.xaf_association_parser import XafAssociationParser


@dataclass
class HpoaAssociationParser(XafAssociationParser):
    """Parsers for Hpoa format."""

    comment_character: str = "#"

    subject_column: ColumnReference = field(default_factory=lambda: ColumnReference(0))
    subject_label_column: ColumnReference = field(default_factory=lambda: ColumnReference(1))
    # the qualifier column is either empty or NOT; the base parser turns NOT into negation
    predicate_column: ColumnReference = field(default_factory=lambda: ColumnReference(2))
    object_column: ColumnReference = field(default_factory=lambda: ColumnReference(3))

    def post_process(
        self, association: Association
    ) -> List[Union[Association, NegatedAssociation]]:
        # phenotype.hpoa has a column header line that is not marked as a comment
        if association.subject == "database_id":
            return []
        return super().post_process(association)
