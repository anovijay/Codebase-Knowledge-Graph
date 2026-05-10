from __future__ import annotations

import os
import sqlite3
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException

from ckg.api.deps import get_db, get_db_path, get_engine, refresh_engine
from ckg.api.schemas import CreateDRRequest, DRSchema, PatchDRRequest
from ckg.decisions.manager import DecisionManager
from ckg.graph.engine import GraphEngine

router = APIRouter()


def _node_to_dr_schema(node) -> DRSchema:
    attrs = node.attributes or {}
    dr_id = node.key.split("|")[-1] if "|" in node.key else node.key
    return DRSchema(
        key=node.key,
        id=dr_id,
        title=node.label,
        status=node.status,
        type=node.subtype,
        context=node.description,
        affects=[],
    )


@router.get("/api/decisions", response_model=List[DRSchema])
def list_decisions_api(
    db: sqlite3.Connection = Depends(get_db),
    engine: GraphEngine = Depends(get_engine),
):
    from ckg.query.dr import list_decisions
    drs = list_decisions(db)
    return [_node_to_dr_schema(d) for d in drs]


@router.get("/api/decisions/{dr_id}", response_model=DRSchema)
def get_decision_api(
    dr_id: str,
    db: sqlite3.Connection = Depends(get_db),
    engine: GraphEngine = Depends(get_engine),
):
    from ckg.query.dr import get_decision
    detail = get_decision(engine, db, dr_id)
    if detail.node is None:
        raise HTTPException(status_code=404, detail=f"DR not found: {dr_id}")
    schema = _node_to_dr_schema(detail.node)
    schema.affects = [n.key for n in detail.directly_linked]
    return schema


@router.post("/api/decisions", response_model=DRSchema)
def create_decision_api(
    payload: CreateDRRequest,
    db: sqlite3.Connection = Depends(get_db),
    engine: GraphEngine = Depends(get_engine),
    db_path: str = Depends(get_db_path),
):
    repo_root = db_path.replace("/.ckg/ckg.db", "")
    from ckg.config.loader import load_config
    try:
        config = load_config(repo_root)
        decisions_path = os.path.join(repo_root, config.decisions_path)
    except Exception:
        decisions_path = os.path.join(repo_root, "docs/decisions")

    mgr = DecisionManager(db, engine, decisions_path)
    dr = mgr.create_dr(payload.model_dump())
    refresh_engine()
    return DRSchema(
        key=dr.key, id=dr.id, title=dr.title, status=dr.status,
        type=dr.type, context=dr.context, affects=dr.affects,
    )


@router.patch("/api/decisions/{dr_id}", response_model=DRSchema)
def update_decision_status(
    dr_id: str,
    body: PatchDRRequest,
    db: sqlite3.Connection = Depends(get_db),
    engine: GraphEngine = Depends(get_engine),
    db_path: str = Depends(get_db_path),
):
    repo_root = db_path.replace("/.ckg/ckg.db", "")
    from ckg.config.loader import load_config
    try:
        config = load_config(repo_root)
        decisions_path = os.path.join(repo_root, config.decisions_path)
    except Exception:
        decisions_path = os.path.join(repo_root, "docs/decisions")

    mgr = DecisionManager(db, engine, decisions_path)
    try:
        mgr.update_dr_status(dr_id, body.status)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    refresh_engine()
    from ckg.graph.keys import serialize_key
    dr_key = serialize_key("decision_record", "", dr_id)
    row = db.execute("SELECT key, label, status, subtype FROM nodes WHERE key = ?", (dr_key,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"DR not found: {dr_id}")
    return DRSchema(key=row["key"], id=dr_id, title=row["label"], status=row["status"], type=row["subtype"])
