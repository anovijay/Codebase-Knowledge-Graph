from __future__ import annotations

from ckg.graph.engine import GraphEngine
from ckg.query.c4 import get_c4_view


def export_mermaid(engine: GraphEngine, level: int = 2) -> str:
    view = get_c4_view(engine, level)
    lines = ["graph LR"]

    for node in view.nodes:
        label = (node.label or node.key).replace('"', "'")
        style = ""
        if node.status == "RETIRED":
            style = ":::retired"
        lines.append(f'  {_node_id(node.key)}["{label}"]{style}')

    for from_key, to_key, edge_type in view.edges:
        lines.append(f'  {_node_id(from_key)} -->|{edge_type}| {_node_id(to_key)}')

    lines.append("")
    lines.append("  classDef retired stroke-dasharray: 5 5, fill:#f0f0f0")

    return "\n".join(lines)


def _node_id(key: str) -> str:
    return key.replace("|", "_").replace("/", "_").replace(" ", "_").replace(".", "_").replace("-", "_")
