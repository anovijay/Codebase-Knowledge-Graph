from __future__ import annotations

import json
import sqlite3
from typing import Any, Dict, List, Optional

from mcp.server.fastmcp import FastMCP

from ckg.graph.engine import GraphEngine
from ckg.query.c4 import get_c4_view
from ckg.query.dr import get_decision, list_decisions
from ckg.query.impact import impact_analysis
from ckg.query.lineage import get_lineage


def register_tools(mcp: FastMCP, db_path: str, engine: GraphEngine) -> None:

    @mcp.tool()
    def find_node(node_key: str) -> str:
        """Find a node by its natural key."""
        node = engine.get_node(node_key)
        if node is None:
            return json.dumps({"error": f"Node not found: {node_key}"})
        return json.dumps({"key": node.key, "type": node.type, "label": node.label, "status": node.status})

    @mcp.tool()
    def get_impact_analysis(node_key: str, depth: int = 2) -> str:
        """Get impact analysis for a node — callers, containers, importers, DRs."""
        result = impact_analysis(engine, node_key, depth=depth)
        if result.node is None:
            return json.dumps({"error": f"Node not found: {node_key}"})
        return json.dumps({
            "node": {"key": result.node.key, "type": result.node.type, "status": result.node.status},
            "callers": [n.key for n in result.callers],
            "callers_depth2": [n.key for n in result.callers_depth2],
            "parent_containers": [n.key for n in result.parent_containers],
            "importers": [n.key for n in result.importers],
            "decisions": {
                "direct": [n.key for n in result.direct_drs],
                "inherited": [{"dr_key": d.dr_key, "from": d.inherited_from} for d in result.inherited_drs],
            },
        }, indent=2)

    @mcp.tool()
    def get_c4(level: int, node_key: Optional[str] = None) -> str:
        """Get the C4 architecture view at the given level (1-4)."""
        view = get_c4_view(engine, level, node_key)
        return json.dumps({
            "level": level,
            "nodes": [{"key": n.key, "type": n.type, "label": n.label} for n in view.nodes],
            "edges": [{"from": f, "to": t, "type": et} for f, t, et in view.edges],
        }, indent=2)

    @mcp.tool()
    def get_node_lineage(node_key: str) -> str:
        """Get the change history and release membership for a node."""
        conn = sqlite3.connect(db_path)
        try:
            result = get_lineage(engine, conn, node_key)
        finally:
            conn.close()
        if result.node is None:
            return json.dumps({"error": f"Node not found: {node_key}"})
        return json.dumps({
            "node": {"key": result.node.key, "type": result.node.type},
            "events": [
                {
                    "event_type": e.event_type,
                    "commit_hash": e.commit_hash,
                    "release_version": e.release_version,
                }
                for e in result.events
            ],
            "decisions": {
                "direct": [n.key for n in result.direct_drs],
                "inherited": [{"dr_key": d.dr_key, "from": d.inherited_from} for d in result.inherited_drs],
            },
        }, indent=2)

    @mcp.tool()
    def get_callers(node_key: str) -> str:
        """Get all nodes that call this node (CALLS edges)."""
        callers = engine.get_callers(node_key)
        return json.dumps([{"key": n.key, "type": n.type, "label": n.label} for n in callers])

    @mcp.tool()
    def get_callees(node_key: str) -> str:
        """Get all nodes that this node calls (CALLS edges)."""
        callees = engine.get_callees(node_key)
        return json.dumps([{"key": n.key, "type": n.type, "label": n.label} for n in callees])

    @mcp.tool()
    def get_component(node_key: str) -> str:
        """Get the component that this node belongs to (via HOSTED_IN)."""
        comp = engine.get_component(node_key)
        if comp is None:
            return json.dumps({"component": None})
        return json.dumps({"component": {"key": comp.key, "type": comp.type, "label": comp.label}})

    @mcp.tool()
    def get_context(node_key: str) -> str:
        """Get full context for a node: callers, callees, parent, DRs, component."""
        node = engine.get_node(node_key)
        if node is None:
            return json.dumps({"error": f"Node not found: {node_key}"})
        return json.dumps({
            "node": {"key": node.key, "type": node.type, "label": node.label, "status": node.status},
            "callers": [n.key for n in engine.get_callers(node_key)],
            "callees": [n.key for n in engine.get_callees(node_key)],
            "parent": engine.get_parent(node_key).key if engine.get_parent(node_key) else None,
            "component": engine.get_component(node_key).key if engine.get_component(node_key) else None,
            "decisions": {
                "direct": [n.key for n in engine.get_direct_drs(node_key)],
                "inherited": [{"dr_key": d.dr_key, "from": d.inherited_from} for d in engine.get_inherited_drs(node_key)],
            },
        }, indent=2)

    @mcp.tool()
    def list_drs(type_filter: Optional[str] = None) -> str:
        """List all decision records, optionally filtered by type."""
        conn = sqlite3.connect(db_path)
        try:
            drs = list_decisions(conn, type_filter)
        finally:
            conn.close()
        return json.dumps([
            {"key": d.key, "label": d.label, "status": d.status, "subtype": d.subtype}
            for d in drs
        ])

    @mcp.tool()
    def get_dr(dr_id: str) -> str:
        """Get a decision record with all linked nodes."""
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
            "decisions": {"direct": [], "inherited": []},
        }, indent=2)

    @mcp.tool()
    def get_release(version: str) -> str:
        """Get details of a specific release."""
        conn = sqlite3.connect(db_path)
        try:
            row = conn.execute(
                "SELECT version, type, summary, breaking, released_at, drs_closed, drs_opened "
                "FROM releases WHERE version = ?", (version,)
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            return json.dumps({"error": f"Release not found: {version}"})
        import json as _json
        return json.dumps({
            "version": row[0], "type": row[1], "summary": row[2],
            "breaking": bool(row[3]), "released_at": row[4],
            "drs_closed": _json.loads(row[5] or "[]"),
            "drs_opened": _json.loads(row[6] or "[]"),
        }, indent=2)

    @mcp.prompt()
    def session_context() -> str:
        """System overview, active DRs, and last sync time for Claude Code."""
        conn = sqlite3.connect(db_path)
        try:
            system = conn.execute(
                "SELECT label, description FROM nodes WHERE type='system' LIMIT 1"
            ).fetchone()
            active_dr_count = conn.execute(
                "SELECT COUNT(*) FROM nodes WHERE type='decision_record' AND status='Proposed'"
            ).fetchone()[0]
            last_release = conn.execute(
                "SELECT version FROM releases ORDER BY id DESC LIMIT 1"
            ).fetchone()
        finally:
            conn.close()

        repo_root = db_path.replace("/.ckg/ckg.db", "")
        meta = read_meta(repo_root)

        parts = [
            f"# CKG Session Context",
            f"",
            f"**System:** {system[0] if system else 'unknown'}",
        ]
        if system and system[1]:
            parts.append(f"**Description:** {system[1]}")
        parts.extend([
            f"**Last sync:** {meta.get('last_sync_at') or 'never'}",
            f"**Active DRs (Proposed):** {active_dr_count}",
            f"**Latest release:** {last_release[0] if last_release else 'none'}",
            f"",
            f"Use `get_context(node_key)` to get full context for any node before making changes.",
        ])
        return "\n".join(parts)


def read_meta(repo_root: str) -> dict:
    from ckg.config.metadata import read_metadata
    return read_metadata(f"{repo_root}/.ckg")
