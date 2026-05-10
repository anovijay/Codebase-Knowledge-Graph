from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from ckg.graph.engine import GraphEngine, Node


@dataclass
class C4View:
    level: int
    nodes: List[Node] = field(default_factory=list)
    edges: List[Tuple[str, str, str]] = field(default_factory=list)  # (from, to, type)
    context_key: Optional[str] = None


def get_c4_view(engine: GraphEngine, level: int, node_key: Optional[str] = None) -> C4View:
    if level == 1:
        return _l1_view(engine)
    elif level == 2:
        return _l2_view(engine)
    elif level == 3:
        return _l3_view(engine, node_key)
    elif level == 4:
        return _l4_view(engine, node_key)
    raise ValueError(f"Invalid C4 level: {level}")


def _l1_view(engine: GraphEngine) -> C4View:
    nodes = [n for n in engine.all_nodes() if n.type in ("system", "actor", "external_service")]
    uses_edges = [(f, t, "USES") for f, t in engine.edges_of_type("USES")]
    dep_edges = [(f, t, "DEPENDS_ON") for f, t in engine.edges_of_type("DEPENDS_ON")]
    return C4View(level=1, nodes=nodes, edges=uses_edges + dep_edges)


def _l2_view(engine: GraphEngine) -> C4View:
    nodes = [n for n in engine.all_nodes() if n.type in ("system", "actor", "external_service", "container")]
    comm_edges = [(f, t, "COMMUNICATES_WITH") for f, t in engine.edges_of_type("COMMUNICATES_WITH")]
    contains_edges = [(f, t, "CONTAINS") for f, t in engine.edges_of_type("CONTAINS")
                      if engine.get_node(t) and engine.get_node(t).type == "container"]
    uses_edges = [(f, t, "USES") for f, t in engine.edges_of_type("USES")]
    return C4View(level=2, nodes=nodes, edges=comm_edges + contains_edges + uses_edges)


def _l3_view(engine: GraphEngine, node_key: Optional[str]) -> C4View:
    if node_key is None:
        nodes = [n for n in engine.all_nodes() if n.type == "component"]
        edges = [(f, t, "HOSTED_IN") for f, t in engine.edges_of_type("HOSTED_IN")]
        return C4View(level=3, nodes=nodes, edges=edges)

    # Components in a specific container
    container_node = engine.get_node(node_key)
    if container_node is None:
        return C4View(level=3, context_key=node_key)

    components = [
        engine.get_node(pred)
        for pred in engine.edges_of_type("HOSTED_IN")
        if pred[1] == node_key and engine.get_node(pred[0]) is not None
    ]
    nodes = [c for c in components if c is not None] + [container_node]
    edges = [(f, t, "HOSTED_IN") for f, t in engine.edges_of_type("HOSTED_IN") if t == node_key]
    return C4View(level=3, nodes=nodes, edges=edges, context_key=node_key)


def _l4_view(engine: GraphEngine, node_key: Optional[str]) -> C4View:
    if node_key is None:
        return C4View(level=4)

    component_node = engine.get_node(node_key)
    if component_node is None:
        return C4View(level=4, context_key=node_key)

    # All nodes within a component (HOSTED_IN target)
    children = engine.get_children(node_key)
    all_nodes = [component_node] + children

    relevant_types = {"CALLS", "INHERITS", "EXPOSES", "VALIDATES"}
    node_keys = {n.key for n in all_nodes}
    edges = [
        (f, t, et)
        for et in relevant_types
        for f, t in engine.edges_of_type(et)
        if f in node_keys or t in node_keys
    ]
    return C4View(level=4, nodes=all_nodes, edges=edges, context_key=node_key)
