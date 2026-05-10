from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from typing import List, Optional

from ckg.graph.engine import GraphEngine, Node


@dataclass
class DRDetail:
    node: Optional[Node]
    directly_linked: List[Node] = field(default_factory=list)
    descendants: List[Node] = field(default_factory=list)


def list_decisions(db_conn: sqlite3.Connection, type_filter: Optional[str] = None) -> List[Node]:
    from ckg.graph.engine import Node
    query = "SELECT key, type, label, status, subtype, description, first_seen_commit, last_seen_commit, attributes FROM nodes WHERE type = 'decision_record'"
    params = []
    if type_filter:
        query += " AND subtype = ?"
        params.append(type_filter)
    query += " ORDER BY key"
    rows = db_conn.execute(query, params).fetchall()
    import json
    results = []
    for row in rows:
        attrs = None
        if row[8]:
            try:
                attrs = json.loads(row[8])
            except Exception:
                pass
        results.append(Node(
            key=row[0], type=row[1], label=row[2], status=row[3],
            subtype=row[4], description=row[5], first_seen_commit=row[6],
            last_seen_commit=row[7], attributes=attrs,
        ))
    return results


def get_decision(engine: GraphEngine, db_conn: sqlite3.Connection, dr_id: str) -> DRDetail:
    from ckg.graph.keys import serialize_key
    dr_key = serialize_key("decision_record", "", dr_id)

    dr_node = engine.get_node(dr_key)
    if dr_node is None:
        return DRDetail(node=None)

    directly_linked: List[Node] = []
    for n in engine.all_nodes():
        drs = engine.get_direct_drs(n.key)
        if any(d.key == dr_key for d in drs):
            directly_linked.append(n)

    descendants: List[Node] = []
    _collect_descendants(engine, dr_key, descendants, set())

    return DRDetail(
        node=dr_node,
        directly_linked=directly_linked,
        descendants=descendants,
    )


def _collect_descendants(engine: GraphEngine, key: str, result: List[Node], seen: set) -> None:
    for child in engine.get_children(key):
        if child.key not in seen:
            seen.add(child.key)
            result.append(child)
            _collect_descendants(engine, child.key, result, seen)
