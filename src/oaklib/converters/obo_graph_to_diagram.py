"""Text diagram exports for OBO graphs."""

import json

from oaklib.datamodels.obograph import Graph

DIAGRAM_FORMATS = ("mermaid", "d2")


def _mermaid_label(value: str) -> str:
    text = " ".join(value.splitlines())
    return "".join(f"#{ord(char)};" if char in '#"|<>`&' else char for char in text)


def _d2_label(value: str) -> str:
    return json.dumps(value, ensure_ascii=False).replace("${", r"\${")


def graph_to_diagram(graph: Graph, format: str) -> str:
    """Render an OBO graph as Mermaid or D2 source."""
    nodes = {node.id: node.lbl or node.id for node in graph.nodes}
    edges = sorted(graph.edges, key=lambda edge: (edge.sub, edge.pred, edge.obj))
    for edge in edges:
        nodes.setdefault(edge.sub, edge.sub)
        nodes.setdefault(edge.obj, edge.obj)
    identifiers = {node: f"n{i}" for i, node in enumerate(sorted(nodes))}

    if format == "mermaid":
        lines = ["flowchart BT"]
        lines.extend(
            f'    {name}["{_mermaid_label(nodes[node])}"]' for node, name in identifiers.items()
        )
        lines.extend(
            f'    {identifiers[edge.sub]} -->|"{_mermaid_label(edge.pred)}"| {identifiers[edge.obj]}'
            for edge in edges
        )
    elif format == "d2":
        lines = ["direction: up"]
        lines.extend(f"{name}: {_d2_label(nodes[node])}" for node, name in identifiers.items())
        lines.extend(
            f"{identifiers[edge.sub]} -> {identifiers[edge.obj]}: {_d2_label(edge.pred)}"
            for edge in edges
        )
    else:
        raise ValueError(f"Unknown diagram format: {format}")
    return "\n".join(lines) + "\n"
