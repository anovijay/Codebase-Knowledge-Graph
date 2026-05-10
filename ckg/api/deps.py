from __future__ import annotations

import sqlite3
from typing import Generator

from fastapi import HTTPException

from ckg.graph.engine import GraphEngine

_db_path: str | None = None
_engine: GraphEngine | None = None


def configure(db_path: str) -> None:
    global _db_path, _engine
    _db_path = db_path
    _engine = None


def get_engine() -> GraphEngine:
    global _engine, _db_path
    if _db_path is None:
        raise HTTPException(status_code=503, detail="CKG not initialised")
    if _engine is None:
        _engine = GraphEngine.load(_db_path)
    return _engine


def refresh_engine() -> None:
    global _engine
    _engine = None


def get_db() -> Generator[sqlite3.Connection, None, None]:
    if _db_path is None:
        raise HTTPException(status_code=503, detail="CKG not initialised")
    conn = sqlite3.connect(_db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def get_db_path() -> str:
    if _db_path is None:
        raise HTTPException(status_code=503, detail="CKG not initialised")
    return _db_path
