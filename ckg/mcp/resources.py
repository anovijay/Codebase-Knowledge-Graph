from __future__ import annotations

import json
import sqlite3
from typing import Any

from mcp.server.fastmcp import FastMCP

from ckg.config.metadata import read_metadata
from ckg.graph.engine import GraphEngine
from ckg.query.c4 import get_c4_view
from ckg.query.dr import list_decisions


def register_resources(mcp: FastMCP, db_path: str, engine: GraphEngine) -> None:

    @mcp.resource("ckg://system/overview")
    def system_overview() -> str:
        conn = sqlite3.connect(db_path)
        try:
            system_nodes = conn.execute(
                "SELECT key, label, description FROM nodes WHERE type='system'"
            ).fetchall()
            actor_nodes = conn.execute(
                "SELECT key, label FROM nodes WHERE type='actor'"
            ).fetchall()
            ext_nodes = conn.execute(
                "SELECT key, label FROM nodes WHERE type='external_service'"
            ).fetchall()
        finally:
            conn.close()

        repo_root = db_path.replace("/.ckg/ckg.db", "")
        meta = read_metadata(f"{repo_root}/.ckg")

        return json.dumps({
            "system": [{"key": r[0], "label": r[1], "description": r[2]} for r in system_nodes],
            "actors": [{"key": r[0], "label": r[1]} for r in actor_nodes],
            "external_systems": [{"key": r[0], "label": r[1]} for r in ext_nodes],
            "last_sync": meta.get("last_sync_at"),
        }, indent=2)

    @mcp.resource("ckg://architecture/c4/{level}")
    def c4_view(level: str) -> str:
        try:
            lv = int(level)
        except ValueError:
            return json.dumps({"error": f"Invalid level: {level}"})
        view = get_c4_view(engine, lv)
        return json.dumps({
            "level": lv,
            "nodes": [{"key": n.key, "type": n.type, "label": n.label, "status": n.status}
                      for n in view.nodes],
            "edges": [{"from": f, "to": t, "type": et} for f, t, et in view.edges],
        }, indent=2)

    @mcp.resource("ckg://nodes/{node_key}")
    def node_detail(node_key: str) -> str:
        node = engine.get_node(node_key)
        if node is None:
            return json.dumps({"error": f"Node not found: {node_key}"})
        direct_drs = engine.get_direct_drs(node_key)
        inherited_drs = engine.get_inherited_drs(node_key)
        return json.dumps({
            "key": node.key,
            "type": node.type,
            "label": node.label,
            "status": node.status,
            "description": node.description,
            "first_seen_commit": node.first_seen_commit,
            "last_seen_commit": node.last_seen_commit,
            "attributes": node.attributes,
            "decisions": {
                "direct": [n.key for n in direct_drs],
                "inherited": [{"dr_key": d.dr_key, "from": d.inherited_from} for d in inherited_drs],
            },
        }, indent=2)

    @mcp.resource("ckg://decisions")
    def all_decisions() -> str:
        conn = sqlite3.connect(db_path)
        try:
            drs = list_decisions(conn)
        finally:
            conn.close()
        return json.dumps([
            {"key": d.key, "label": d.label, "status": d.status, "subtype": d.subtype}
            for d in drs
        ], indent=2)

    @mcp.resource("ckg://decisions/{dr_id}")
    def decision_detail(dr_id: str) -> str:
        from ckg.query.dr import get_decision
        conn = sqlite3.connect(db_path)
        try:
            detail = get_decision(engine, conn, dr_id)
        finally:
            conn.close()
        if detail.node is None:
            return json.dumps({"error": f"DR not found: {dr_id}"})
        return json.dumps({
            "dr": {"key": detail.node.key, "label": detail.node.label, "status": detail.node.status},
            "directly_linked": [n.key for n in detail.directly_linked],
            "descendants": [n.key for n in detail.descendants],
        }, indent=2)

    @mcp.resource("ckg://releases")
    def all_releases() -> str:
        conn = sqlite3.connect(db_path)
        try:
            rows = conn.execute(
                "SELECT version, type, summary, breaking, released_at FROM releases ORDER BY id DESC"
            ).fetchall()
        finally:
            conn.close()
        return json.dumps([
            {"version": r[0], "type": r[1], "summary": r[2], "breaking": bool(r[3]), "released_at": r[4]}
            for r in rows
        ], indent=2)
