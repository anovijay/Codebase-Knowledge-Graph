from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends

from ckg.api.deps import get_db, get_db_path
from ckg.api.schemas import ContextSchema
from ckg.config.metadata import read_metadata

router = APIRouter()


@router.get("/api/context", response_model=ContextSchema)
def get_context(db: sqlite3.Connection = Depends(get_db), db_path: str = Depends(get_db_path)):
    system = db.execute(
        "SELECT label FROM nodes WHERE type='system' LIMIT 1"
    ).fetchone()
    active_dr_count = db.execute(
        "SELECT COUNT(*) FROM nodes WHERE type='decision_record' AND status='Proposed'"
    ).fetchone()[0]
    latest_release = db.execute(
        "SELECT version FROM releases ORDER BY id DESC LIMIT 1"
    ).fetchone()

    repo_root = db_path.replace("/.ckg/ckg.db", "")
    meta = read_metadata(f"{repo_root}/.ckg")

    return ContextSchema(
        system_name=system["label"] if system else "unknown",
        last_sync_at=meta.get("last_sync_at"),
        active_dr_count=active_dr_count,
        latest_release=latest_release["version"] if latest_release else None,
    )
