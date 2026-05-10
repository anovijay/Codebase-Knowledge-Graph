from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ckg.graph.engine import GraphEngine, InheritedDR, Node


@dataclass
class HistoryEvent:
    commit_hash: str
    event_type: str
    attributes_before: Optional[Dict[str, Any]]
    attributes_after: Optional[Dict[str, Any]]
    recorded_at: Optional[str]
    release_version: Optional[str] = None


@dataclass
class Lineage:
    node: Optional[Node]
    events: List[HistoryEvent] = field(default_factory=list)
    direct_drs: List[Node] = field(default_factory=list)
    inherited_drs: List[InheritedDR] = field(default_factory=list)


def get_lineage(engine: GraphEngine, db_conn: sqlite3.Connection, node_key: str) -> Lineage:
    node = engine.get_node(node_key)

    rows = db_conn.execute("""
        SELECT nh.commit_hash, nh.event_type, nh.attributes_before, nh.attributes_after,
               nh.recorded_at, r.version as release_version
        FROM node_history nh
        LEFT JOIN releases r ON r.commit_hash = nh.commit_hash
        WHERE nh.node_key = ?
        ORDER BY nh.id ASC
    """, (node_key,)).fetchall()

    events: List[HistoryEvent] = []
    for row in rows:
        before = None
        after = None
        if row[2]:
            try:
                before = json.loads(row[2])
            except Exception:
                pass
        if row[3]:
            try:
                after = json.loads(row[3])
            except Exception:
                pass
        events.append(HistoryEvent(
            commit_hash=row[0],
            event_type=row[1],
            attributes_before=before,
            attributes_after=after,
            recorded_at=row[4],
            release_version=row[5],
        ))

    direct_drs = engine.get_direct_drs(node_key) if node else []
    inherited_drs = engine.get_inherited_drs(node_key) if node else []

    return Lineage(
        node=node,
        events=events,
        direct_drs=direct_drs,
        inherited_drs=inherited_drs,
    )
