"""Read local prefix maps and reuse named maps without network requests."""

import csv
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Iterable, Mapping, Union

import yaml
from prefixmaps.datamodel.context import Context
from prefixmaps.io.parser import load_context

from oaklib.constants import OAKLIB_MODULE


def read_prefix_map(path: Union[str, Path]) -> dict[str, str]:
    """Read a YAML mapping or a headerless, two-column TSV prefix map."""
    path = Path(path)
    with path.open(encoding="utf-8", newline="") as stream:
        if path.suffix.lower() == ".tsv":
            reader = csv.reader(stream, delimiter="\t")
            prefixes = {}
            for row in reader:
                if not row:
                    continue
                if len(row) != 2:
                    raise ValueError(f"Expected two tab-separated columns in {path} at line {reader.line_num}")
                prefixes[row[0]] = row[1]
        elif path.suffix.lower() in {".yaml", ".yml"}:
            prefixes = yaml.safe_load(stream)
        else:
            raise ValueError(f"Prefix maps must use .tsv, .yaml, or .yml: {path}")
    return validate_prefix_map(prefixes)


def validate_prefix_map(prefixes) -> dict[str, str]:
    """Require a mapping of non-empty prefixes and expansions."""
    if not isinstance(prefixes, Mapping) or not all(
        isinstance(key, str) and key and isinstance(value, str) and value
        for key, value in prefixes.items()
    ):
        raise ValueError("A prefix map must contain non-empty string prefixes and expansions")
    return dict(prefixes)


def _cache_path(name: str, *, create: bool = False) -> Path:
    if not name or name in {".", ".."} or "/" in name or "\\" in name:
        raise ValueError(f"Invalid prefix map name: {name!r}")
    return OAKLIB_MODULE.join("prefix-maps", name=f"{name}.yml", ensure_exists=create)


def cache_prefix_map(name: str, prefixes: Mapping[str, str]) -> None:
    """Save a custom map under a reusable local name."""
    prefixes = validate_prefix_map(prefixes)
    path = _cache_path(name, create=True)
    stream = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    temporary_path = Path(stream.name)
    try:
        with stream:
            yaml.safe_dump(prefixes, stream)
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def load_named_prefix_maps(names: Iterable[str]) -> dict[str, str]:
    """Read named maps, giving earlier maps precedence on conflicts."""
    names = list(names)
    combined = Context("+".join(names))
    for name in names:
        path = _cache_path(name)
        if path.is_file():
            for prefix, expansion in read_prefix_map(path).items():
                combined.add_prefix(prefix, expansion)
        else:
            combined.combine(load_context("linked_data" if name == "semweb" else name))
    return combined.as_dict()
