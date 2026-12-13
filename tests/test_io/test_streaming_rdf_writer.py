import io
import logging
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import rdflib
from click.testing import CliRunner
from rdflib.namespace import RDFS

from oaklib.cli import main
from oaklib.io.streaming_rdf_writer import StreamingRdfWriter
from tests import EXAMPLE_ONTOLOGY_OBO


class _FailingStream(io.StringIO):
    def write(self, s):
        raise OSError("disk full")


class TestStreamingRdfWriter(unittest.TestCase):
    def test_finish_writes_before_file_close(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = Path(tmpdir) / "out.ttl"
            with open(out_path, "w", encoding="utf-8") as fh:
                writer = StreamingRdfWriter(file=fh)
                writer.add_triple(
                    "http://purl.obolibrary.org/obo/GO_0005634",
                    str(RDFS.label),
                    rdflib.Literal("nucleus"),
                )
                writer.finish()
            # Simulate Click closing the output handle before atexit calls close().
            writer.close()

            content = out_path.read_text(encoding="utf-8")
            self.assertTrue(content.strip())
            graph = rdflib.Graph()
            graph.parse(data=content, format="turtle")
            self.assertIn(
                (
                    rdflib.URIRef("http://purl.obolibrary.org/obo/GO_0005634"),
                    RDFS.label,
                    rdflib.Literal("nucleus"),
                ),
                graph,
            )

    def test_finish_is_idempotent(self):
        buf = io.StringIO()
        writer = StreamingRdfWriter(file=buf)
        writer.add_triple(
            "http://example.org/s",
            str(RDFS.label),
            rdflib.Literal("example"),
        )
        writer.finish()
        first = buf.getvalue()
        writer.finish()
        writer.close()
        self.assertEqual(first, buf.getvalue())

    def test_close_without_finish_writes_when_stream_open(self):
        buf = io.StringIO()
        writer = StreamingRdfWriter(file=buf)
        writer.add_triple(
            "http://example.org/s",
            str(RDFS.label),
            rdflib.Literal("legacy"),
        )
        writer.close()
        writer.close()
        graph = rdflib.Graph()
        graph.parse(data=buf.getvalue(), format="turtle")
        self.assertEqual(1, len(graph))

    def test_close_after_external_close_without_finish_does_not_raise(self):
        buf = io.StringIO()
        writer = StreamingRdfWriter(file=buf)
        writer.add_triple(
            "http://example.org/s",
            str(RDFS.label),
            rdflib.Literal("closed"),
        )
        buf.close()
        writer.close()

    def test_empty_graph_finish(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = Path(tmpdir) / "empty.ttl"
            with open(out_path, "w", encoding="utf-8") as fh:
                writer = StreamingRdfWriter(file=fh)
                with self.assertLogs(level=logging.WARNING) as cm:
                    writer.finish()
            writer.close()
            self.assertTrue(any("No triples found in graph" in msg for msg in cm.output))
            self.assertEqual("", out_path.read_text(encoding="utf-8"))

    def test_finish_propagates_write_error(self):
        writer = StreamingRdfWriter(file=_FailingStream())
        writer.add_triple(
            "http://example.org/s",
            str(RDFS.label),
            rdflib.Literal("fail"),
        )
        with self.assertRaises(OSError):
            writer.finish()

    def test_cli_rdf_output_file_subprocess(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = Path(tmpdir) / "search.ttl"
            proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "oaklib.cli",
                    "-i",
                    str(EXAMPLE_ONTOLOGY_OBO),
                    "search",
                    "nucleus",
                    "-O",
                    "rdf",
                    "--output",
                    str(out_path),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(0, proc.returncode, proc.stderr)
            self.assertNotIn("Exception ignored in atexit callback", proc.stderr)
            self.assertNotIn("ValueError", proc.stderr)
            content = out_path.read_text(encoding="utf-8")
            self.assertTrue(content.strip())
            graph = rdflib.Graph()
            graph.parse(data=content, format="turtle")
            self.assertIn(
                (
                    rdflib.URIRef("http://purl.obolibrary.org/obo/GO_0005634"),
                    RDFS.label,
                    rdflib.Literal("nucleus"),
                ),
                graph,
            )

    def test_cli_prefixes_rdf_output_file_and_stdout_subprocess(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            prefixes_out = Path(tmpdir) / "prefixes.ttl"
            proc_prefixes = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "oaklib.cli",
                    "-i",
                    str(EXAMPLE_ONTOLOGY_OBO),
                    "prefixes",
                    "-O",
                    "rdf",
                    "--output",
                    str(prefixes_out),
                    "GO",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(0, proc_prefixes.returncode, proc_prefixes.stderr)
            self.assertNotIn("Exception ignored in atexit callback", proc_prefixes.stderr)
            prefixes_graph = rdflib.Graph()
            prefixes_graph.parse(data=prefixes_out.read_text(encoding="utf-8"), format="turtle")
            self.assertGreater(len(prefixes_graph), 0)

        proc_stdout = subprocess.run(
            [
                sys.executable,
                "-m",
                "oaklib.cli",
                "-i",
                str(EXAMPLE_ONTOLOGY_OBO),
                "search",
                "nucleus",
                "-O",
                "rdf",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(0, proc_stdout.returncode, proc_stdout.stderr)
        self.assertEqual(1, proc_stdout.stdout.count("GO_0005634"))

    def test_cli_rdf_write_failure_exits_nonzero(self):
        runner = CliRunner()
        with patch.object(StreamingRdfWriter, "finish", side_effect=OSError("disk full")):
            result = runner.invoke(
                main,
                ["-i", str(EXAMPLE_ONTOLOGY_OBO), "search", "nucleus", "-O", "rdf"],
            )
        self.assertNotEqual(0, result.exit_code)

    def test_close_after_file_closed_without_finish_logs_warning_once(self):
        buf = io.StringIO()
        writer = StreamingRdfWriter(file=buf)
        writer.add_triple(
            "http://purl.obolibrary.org/obo/GO_0005634",
            str(RDFS.label),
            rdflib.Literal("nucleus"),
        )
        buf.close()
        with self.assertLogs(level="WARNING") as cm:
            writer.close()
            writer.close()
        warning_msgs = [msg for msg in cm.output if "already closed" in msg]
        self.assertEqual(1, len(warning_msgs))

    def test_close_after_file_closed_with_empty_graph_is_silent(self):
        buf = io.StringIO()
        writer = StreamingRdfWriter(file=buf)
        buf.close()
        with self.assertNoLogs(level="WARNING"):
            writer.close()

    def test_finish_after_close_on_closed_file_raises_value_error(self):
        buf = io.StringIO()
        writer = StreamingRdfWriter(file=buf)
        writer.add_triple(
            "http://purl.obolibrary.org/obo/GO_0005634",
            str(RDFS.label),
            rdflib.Literal("nucleus"),
        )
        buf.close()
        writer.close()
        with self.assertRaises(ValueError):
            writer.finish()
