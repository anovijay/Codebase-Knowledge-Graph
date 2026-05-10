from __future__ import annotations

import os
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ckg.graph.edges import EdgeType
from ckg.graph.engine import GraphEngine, Node
from ckg.graph.keys import serialize_key
from ckg.graph.nodes import NodeType
from ckg.graph.storage import upsert_edge, upsert_node

_DR_ID_PATTERN = re.compile(r"^dr-(\d{4})$")


@dataclass
class DR:
    id: str
    key: str
    title: str
    status: str
    type: Optional[str]
    context: Optional[str]
    decision: Optional[str]
    consequences: Optional[str]
    affects: List[str]


class DecisionManager:
    def __init__(self, db_conn: sqlite3.Connection, engine: GraphEngine, decisions_path: str):
        self._conn = db_conn
        self._engine = engine
        self._decisions_path = decisions_path

    def create_dr(self, payload: Dict[str, Any]) -> DR:
        dr_id = self._next_dr_id()
        title = payload.get("title", "")
        slug = _slugify(title)
        filename = f"{dr_id}-{slug}.md" if slug else f"{dr_id}.md"

        os.makedirs(self._decisions_path, exist_ok=True)
        md_path = os.path.join(self._decisions_path, filename)

        affects: List[str] = payload.get("affects", [])
        affects_display = [k.replace("|", ":") for k in affects]

        frontmatter_affects = "\n".join(f"  - {a}" for a in affects_display)
        md_content = f"""---
id: {dr_id}
title: "{title}"
type: {payload.get('type', 'Architecture')}
status: Proposed
date: {datetime.now(timezone.utc).date().isoformat()}
affects:
{frontmatter_affects if frontmatter_affects else '  []'}
---

## Context

{payload.get('context', '')}

## Decision

{payload.get('decision', '')}

## Consequences

{payload.get('consequences', '')}
"""
        with open(md_path, "w") as f:
            f.write(md_content)

        dr_key = serialize_key(NodeType.DECISION_RECORD, "", dr_id)
        upsert_node(self._conn, {
            "key": dr_key,
            "type": NodeType.DECISION_RECORD.value,
            "label": title,
            "status": "Proposed",
            "subtype": payload.get("type"),
            "description": payload.get("context", "")[:200] if payload.get("context") else None,
            "attributes": {"file": md_path},
        })

        for node_key in affects:
            upsert_edge(self._conn, {
                "from_node": node_key,
                "to_node": dr_key,
                "type": EdgeType.SHAPED_BY,
            })

        drives = payload.get("drives")
        if drives:
            drives_key = serialize_key(NodeType.DECISION_RECORD, "", drives)
            upsert_edge(self._conn, {
                "from_node": dr_key,
                "to_node": drives_key,
                "type": EdgeType.DRIVES,
            })

        supersedes = payload.get("supersedes")
        if supersedes:
            old_key = serialize_key(NodeType.DECISION_RECORD, "", supersedes)
            upsert_edge(self._conn, {
                "from_node": dr_key,
                "to_node": old_key,
                "type": EdgeType.SUPERSEDES,
            })
            self._conn.execute(
                "UPDATE nodes SET status = 'Superseded', updated_at = ? WHERE key = ?",
                (datetime.now(timezone.utc).isoformat(), old_key),
            )

        self._conn.commit()

        return DR(
            id=dr_id,
            key=dr_key,
            title=title,
            status="Proposed",
            type=payload.get("type"),
            context=payload.get("context"),
            decision=payload.get("decision"),
            consequences=payload.get("consequences"),
            affects=affects,
        )

    def update_dr_status(self, dr_id: str, new_status: str) -> None:
        _VALID_TRANSITIONS = {
            "Proposed": {"Accepted"},
            "Accepted": {"Deprecated", "Superseded"},
            "Deprecated": {"Superseded"},
        }
        dr_key = serialize_key(NodeType.DECISION_RECORD, "", dr_id)
        row = self._conn.execute(
            "SELECT status FROM nodes WHERE key = ?", (dr_key,)
        ).fetchone()
        if row is None:
            raise ValueError(f"DR not found: {dr_id}")
        current_status = row[0]
        allowed = _VALID_TRANSITIONS.get(current_status, set())
        if new_status not in allowed:
            raise ValueError(f"Invalid transition: {current_status} → {new_status}")
        self._conn.execute(
            "UPDATE nodes SET status = ?, updated_at = ? WHERE key = ?",
            (new_status, datetime.now(timezone.utc).isoformat(), dr_key),
        )
        self._conn.commit()

    def get_dr_node(self, dr_id: str) -> Optional[Node]:
        dr_key = serialize_key(NodeType.DECISION_RECORD, "", dr_id)
        return self._engine.get_node(dr_key)

    def _next_dr_id(self) -> str:
        rows = self._conn.execute(
            "SELECT key FROM nodes WHERE type = 'decision_record' ORDER BY key DESC"
        ).fetchall()
        max_num = 0
        for row in rows:
            key = row[0]
            parts = key.split("|")
            if len(parts) == 3:
                m = _DR_ID_PATTERN.match(parts[2])
                if m:
                    max_num = max(max_num, int(m.group(1)))
        return f"dr-{max_num + 1:04d}"


def _slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")[:50]
