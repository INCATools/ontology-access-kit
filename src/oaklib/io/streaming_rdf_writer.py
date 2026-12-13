import atexit
import logging
from dataclasses import dataclass, field
from typing import Type

import rdflib
from linkml_runtime.dumpers import rdflib_dumper
from linkml_runtime.utils.yamlutils import YAMLRoot
from rdflib import SH
from rdflib.term import Node

from oaklib.datamodels.obograph import RDF, PrefixDeclaration
from oaklib.datamodels.vocabulary import LABEL_PREDICATE
from oaklib.io.streaming_writer import StreamingWriter
from oaklib.types import CURIE


@dataclass
class StreamingRdfWriter(StreamingWriter):
    """
    A writer that emits one frame at a time in RDF
    """

    graph: rdflib.Graph = None
    dialect: str = field(default_factory=lambda: "ttl")
    uses_schemaview = True
    _finished: bool = field(default=False, init=False, repr=False)
    _closed: bool = field(default=False, init=False, repr=False)

    def emit_curie(self, curie: CURIE, label=None):
        oi = self.ontology_interface
        if label is None:
            label = oi.label(curie)
        if label:
            self.add_triple(
                oi.curie_to_uri(curie), oi.curie_to_uri(LABEL_PREDICATE), rdflib.Literal(label)
            )

    def emit_obj(self, obj: YAMLRoot):
        if self.graph is None:
            self.graph = rdflib.Graph()
        g = rdflib_dumper.as_rdf_graph(obj, schemaview=self.schemaview)
        for t in g:
            self.graph.add(t)

    def add_triple(self, s: str, p: str, o: Node):
        if self.graph is None:
            self.graph = rdflib.Graph()
        self.graph.add((rdflib.URIRef(s), rdflib.URIRef(p), o))

    def finish(self):
        if self._finished:
            return
        try:
            if self.graph is None:
                logging.warning("No triples found in graph")
                self.file.write("")
            else:
                self.file.write(self.graph.serialize(format=self.dialect))
            self.file.flush()
            self._finished = True
        finally:
            atexit.unregister(self.close)

    def close(self):
        if self._finished or self._closed:
            return
        if getattr(self.file, "closed", False):
            self._closed = True
            atexit.unregister(self.close)
            if self.graph is not None:
                logging.warning("Output file is already closed; RDF triples could not be written")
            return
        self.finish()

    def emit_dict(self, obj: dict, object_type: Type = None):
        if object_type == PrefixDeclaration:
            if self.graph is None:
                self.graph = rdflib.Graph()
            g = self.graph
            nsm = g.namespace_manager
            nsm.bind("sh", SH)
            for k, v in obj.items():
                nsm.bind(k, v)
                bnode = rdflib.BNode()
                g.add((bnode, RDF.type, SH.PrefixDeclaration))
                g.add((bnode, SH.prefix, rdflib.Literal(k)))
                g.add((bnode, SH.namespace, rdflib.URIRef(v)))
        else:
            raise NotImplementedError
