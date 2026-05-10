from __future__ import annotations

import json
import sqlite3
from typing import Any, Dict


def export_json(db_conn: sqlite3.Connection) -> Dict[str, Any]:
    db_conn.row_factory = sqlite3.Row

    nodes = []
    for row in db_conn.execute("SELECT * FROM nodes"):
        d = dict(row)
        if d.get("attributes"):
            try:
                d["attributes"] = json.loads(d["attributes"])
            except Exception:
                pass
        nodes.append(d)

    edges = []
    for row in db_conn.execute("SELECT * FROM edges"):
        d = dict(row)
        if d.get("attributes"):
            try:
                d["attributes"] = json.loads(d["attributes"])
            except Exception:
                pass
        edges.append(d)

    drs = []
    for row in db_conn.execute("SELECT * FROM nodes WHERE type = 'decision_record'"):
        d = dict(row)
        if d.get("attributes"):
            try:
                d["attributes"] = json.loads(d["attributes"])
            except Exception:
                pass
        drs.append(d)

    releases = []
    for row in db_conn.execute("SELECT * FROM releases"):
        d = dict(row)
        for col in ("drs_closed", "drs_opened"):
            if d.get(col):
                try:
                    d[col] = json.loads(d[col])
                except Exception:
                    pass
        releases.append(d)

    return {
        "nodes": nodes,
        "edges": edges,
        "decisions": drs,
        "releases": releases,
    }
