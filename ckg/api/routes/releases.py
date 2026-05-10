from __future__ import annotations

import json
import sqlite3
from typing import List

from fastapi import APIRouter, Depends, HTTPException

from ckg.api.deps import get_db
from ckg.api.schemas import ReleaseSchema

router = APIRouter()


def _row_to_schema(row) -> ReleaseSchema:
    return ReleaseSchema(
        version=row["version"],
        type=row["type"],
        summary=row["summary"],
        breaking=bool(row["breaking"]),
        released_at=row["released_at"],
        drs_closed=json.loads(row["drs_closed"] or "[]"),
        drs_opened=json.loads(row["drs_opened"] or "[]"),
    )


@router.get("/api/releases", response_model=List[ReleaseSchema])
def list_releases(db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute(
        "SELECT version, type, summary, breaking, released_at, drs_closed, drs_opened "
        "FROM releases ORDER BY id DESC"
    ).fetchall()
    return [_row_to_schema(row) for row in rows]


@router.get("/api/releases/{version}", response_model=ReleaseSchema)
def get_release(version: str, db: sqlite3.Connection = Depends(get_db)):
    row = db.execute(
        "SELECT version, type, summary, breaking, released_at, drs_closed, drs_opened "
        "FROM releases WHERE version = ?", (version,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Release not found: {version}")
    return _row_to_schema(row)
