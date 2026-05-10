from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import networkx as nx


@dataclass
class Node:
    key: str
    type: str
    label: Optional[str]
    status: str
    subtype: Optional[str]
    description: Optional[str]
    first_seen_commit: Optional[str]
    last_seen_commit: Optional[str]
    attributes: Optional[Dict[str, Any]]


@dataclass
class InheritedDR:
    dr_key: str
    inherited_from: str


class GraphEngine:
    def __init__(self, graph: nx.DiGraph, nodes: Dict[str, Node]):
        self._graph = graph
        self._nodes = nodes

    @classmethod
    def load(cls, db_path: str) -> "GraphEngine":
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        try:
            nodes: Dict[str, Node] = {}
            for row in conn.execute("SELECT * FROM nodes"):
                import json
                attrs = None
                if row["attributes"]:
                    try:
                        attrs = json.loads(row["attributes"])
                    except Exception:
                        pass
                nodes[row["key"]] = Node(
                    key=row["key"],
                    type=row["type"],
                    label=row["label"],
                    status=row["status"],
                    subtype=row["subtype"],
                    description=row["description"],
                    first_seen_commit=row["first_seen_commit"],
                    last_seen_commit=row["last_seen_commit"],
                    attributes=attrs,
                )

            graph = nx.DiGraph()
            graph.add_nodes_from(nodes.keys())

            for row in conn.execute("SELECT type, from_node, to_node FROM edges"):
                graph.add_edge(row["from_node"], row["to_node"], type=row["type"])

        finally:
            conn.close()

        return cls(graph, nodes)

    def get_node(self, key: str) -> Optional[Node]:
        return self._nodes.get(key)

    def get_callers(self, key: str) -> List[Node]:
        return [
            self._nodes[n] for n in self._graph.predecessors(key)
            if self._graph[n][key].get("type") == "CALLS"
            and n in self._nodes
        ]

    def get_callees(self, key: str) -> List[Node]:
        return [
            self._nodes[n] for n in self._graph.successors(key)
            if self._graph[key][n].get("type") == "CALLS"
            and n in self._nodes
        ]

    def get_parent(self, key: str) -> Optional[Node]:
        for pred in self._graph.predecessors(key):
            if self._graph[pred][key].get("type") == "CONTAINS" and pred in self._nodes:
                return self._nodes[pred]
        return None

    def get_children(self, key: str) -> List[Node]:
        return [
            self._nodes[n] for n in self._graph.successors(key)
            if self._graph[key][n].get("type") == "CONTAINS"
            and n in self._nodes
        ]

    def get_direct_drs(self, key: str) -> List[Node]:
        return [
            self._nodes[n] for n in self._graph.successors(key)
            if self._graph[key][n].get("type") == "SHAPED_BY"
            and n in self._nodes
        ]

    def get_inherited_drs(self, key: str) -> List[InheritedDR]:
        results: List[InheritedDR] = []
        current = key
        while True:
            parent = self.get_parent(current)
            if parent is None:
                break
            for dr in self.get_direct_drs(parent.key):
                results.append(InheritedDR(dr_key=dr.key, inherited_from=parent.key))
            current = parent.key
        return results

    def get_component(self, key: str) -> Optional[Node]:
        for pred in self._graph.predecessors(key):
            if self._graph[pred][key].get("type") == "HOSTED_IN" and pred in self._nodes:
                return self._nodes[pred]
        # Walk up CONTAINS chain
        parent = self.get_parent(key)
        if parent:
            return self.get_component(parent.key)
        return None

    def get_imports(self, key: str) -> List[Node]:
        return [
            self._nodes[n] for n in self._graph.successors(key)
            if self._graph[key][n].get("type") == "IMPORTS"
            and n in self._nodes
        ]

    def get_importers(self, key: str) -> List[Node]:
        return [
            self._nodes[n] for n in self._graph.predecessors(key)
            if self._graph[n][key].get("type") == "IMPORTS"
            and n in self._nodes
        ]

    def all_nodes(self) -> List[Node]:
        return list(self._nodes.values())

    def edges_of_type(self, edge_type: str):
        return [
            (u, v) for u, v, data in self._graph.edges(data=True)
            if data.get("type") == edge_type
        ]
