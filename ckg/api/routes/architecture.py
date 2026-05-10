from __future__ import annotations

import re
import sqlite3
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ckg.api.deps import get_db, refresh_engine
from ckg.graph.keys import serialize_key
from ckg.graph.storage import upsert_node, upsert_edge

router = APIRouter()

_ARCH_TYPES = {"system", "actor", "external_service", "container"}


def _slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower().strip()).strip("_")


class CreateNodeRequest(BaseModel):
    type: str
    label: str
    description: Optional[str] = None


class UpdateNodeRequest(BaseModel):
    label: Optional[str] = None
    description: Optional[str] = None


class CreateEdgeRequest(BaseModel):
    from_node: str
    to_node: str
    type: str


class DeleteEdgeRequest(BaseModel):
    from_node: str
    to_node: str
    type: str


@router.post("/api/architecture/nodes", status_code=201)
def create_node(req: CreateNodeRequest, conn: sqlite3.Connection = Depends(get_db)):
    if req.type not in _ARCH_TYPES:
        raise HTTPException(400, f"type must be one of {sorted(_ARCH_TYPES)}")
    key = serialize_key(req.type, "", _slugify(req.label))
    existing = conn.execute("SELECT key FROM nodes WHERE key=?", (key,)).fetchone()
    if existing:
        raise HTTPException(409, f"Node '{key}' already exists")
    upsert_node(conn, {
        "key": key,
        "type": req.type,
        "label": req.label,
        "description": req.description,
        "status": "ACTIVE",
    })
    conn.commit()
    refresh_engine()
    return {"key": key}


@router.patch("/api/architecture/nodes/{key:path}")
def update_node(key: str, req: UpdateNodeRequest, conn: sqlite3.Connection = Depends(get_db)):
    if not conn.execute("SELECT key FROM nodes WHERE key=?", (key,)).fetchone():
        raise HTTPException(404, "Node not found")
    updates: dict = {}
    if req.label is not None:
        updates["label"] = req.label
    if req.description is not None:
        updates["description"] = req.description
    if updates:
        set_clause = ", ".join(f"{k}=?" for k in updates)
        conn.execute(f"UPDATE nodes SET {set_clause} WHERE key=?", (*updates.values(), key))
        conn.commit()
    refresh_engine()
    return {"key": key}


@router.delete("/api/architecture/nodes/{key:path}", status_code=204)
def delete_node(key: str, conn: sqlite3.Connection = Depends(get_db)):
    if not conn.execute("SELECT key FROM nodes WHERE key=?", (key,)).fetchone():
        raise HTTPException(404, "Node not found")
    conn.execute("DELETE FROM edges WHERE from_node=? OR to_node=?", (key, key))
    conn.execute("DELETE FROM nodes WHERE key=?", (key,))
    conn.commit()
    refresh_engine()


@router.post("/api/architecture/edges", status_code=201)
def create_edge(req: CreateEdgeRequest, conn: sqlite3.Connection = Depends(get_db)):
    for k in (req.from_node, req.to_node):
        if not conn.execute("SELECT key FROM nodes WHERE key=?", (k,)).fetchone():
            raise HTTPException(404, f"Node '{k}' not found")
    upsert_edge(conn, {"from_node": req.from_node, "to_node": req.to_node, "type": req.type})
    conn.commit()
    refresh_engine()
    return {"from_node": req.from_node, "to_node": req.to_node, "type": req.type}


@router.delete("/api/architecture/edges", status_code=204)
def delete_edge(req: DeleteEdgeRequest, conn: sqlite3.Connection = Depends(get_db)):
    conn.execute(
        "DELETE FROM edges WHERE from_node=? AND to_node=? AND type=?",
        (req.from_node, req.to_node, req.type),
    )
    conn.commit()
    refresh_engine()
