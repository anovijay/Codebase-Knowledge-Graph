from __future__ import annotations

import sqlite3
from typing import List

from fastapi import APIRouter, Depends

from ckg.api.deps import get_db
from ckg.api.schemas import SyncRunSchema, SyncWarningSchema

router = APIRouter()


@router.get("/api/sync/history", response_model=List[SyncRunSchema])
def sync_history(db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute(
        "SELECT id, status, started_at, completed_at, commits_processed, nodes_added, "
        "nodes_modified, nodes_retired, error_message FROM syncs ORDER BY id DESC LIMIT 50"
    ).fetchall()
    return [
        SyncRunSchema(
            id=row["id"],
            status=row["status"],
            started_at=row["started_at"],
            completed_at=row["completed_at"],
            commits_processed=row["commits_processed"] or 0,
            nodes_added=row["nodes_added"] or 0,
            nodes_modified=row["nodes_modified"] or 0,
            nodes_retired=row["nodes_retired"] or 0,
            error_message=row["error_message"],
        )
        for row in rows
    ]


@router.get("/api/sync/warnings", response_model=List[SyncWarningSchema])
def sync_warnings(db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute(
        "SELECT sync_id, commit_hash, warning, recorded_at FROM sync_warnings ORDER BY id DESC LIMIT 100"
    ).fetchall()
    return [
        SyncWarningSchema(
            sync_id=row["sync_id"],
            commit_hash=row["commit_hash"],
            warning=row["warning"],
            recorded_at=row["recorded_at"],
        )
        for row in rows
    ]
