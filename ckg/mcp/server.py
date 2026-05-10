from __future__ import annotations

import asyncio
import os
import sqlite3
from typing import Optional

from mcp.server.fastmcp import FastMCP

from ckg.graph.engine import GraphEngine
from ckg.mcp.resources import register_resources
from ckg.mcp.tools import register_tools

mcp = FastMCP("ckg")

_db_path: Optional[str] = None
_engine: Optional[GraphEngine] = None


def _get_engine(db_path: str) -> GraphEngine:
    global _engine, _db_path
    if _engine is None or _db_path != db_path:
        _engine = GraphEngine.load(db_path)
        _db_path = db_path
    return _engine


def start_server(repo_root: str, port: Optional[int] = None) -> None:
    """Start the MCP server using stdio transport (port is a no-op)."""
    db_path = os.path.join(repo_root, ".ckg", "ckg.db")
    if not os.path.exists(db_path):
        raise RuntimeError(f"CKG not initialised — run 'ckg init' first")

    engine = GraphEngine.load(db_path)
    register_resources(mcp, db_path, engine)
    register_tools(mcp, db_path, engine)

    mcp.run(transport="stdio")
