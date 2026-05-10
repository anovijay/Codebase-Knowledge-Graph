from __future__ import annotations

import sqlite3
from typing import Any, Dict, List

from fastapi import APIRouter, Depends

from ckg.api.deps import get_db, get_engine
from ckg.graph.engine import GraphEngine

router = APIRouter()


@router.get("/api/database", response_model=List[Dict[str, Any]])
def get_database(engine: GraphEngine = Depends(get_engine)):
    """Return all table and view nodes with their REFERENCES edges."""
    db_nodes = [n for n in engine.all_nodes() if n.type in ("table", "view")]
    result = []
    for node in db_nodes:
        refs = engine.edges_of_type("REFERENCES")
        linked = [t for f, t in refs if f == node.key] + [f for f, t in refs if t == node.key]
        result.append({
            "key": node.key,
            "type": node.type,
            "label": node.label,
            "status": node.status,
            "references": linked,
        })
    return result


@router.get("/api/database/migrations", response_model=List[Dict[str, Any]])
def get_migrations(engine: GraphEngine = Depends(get_engine)):
    """Return all migration nodes ordered by first_seen_commit."""
    migrations = [n for n in engine.all_nodes() if n.type == "migration"]
    return [
        {
            "key": n.key,
            "label": n.label,
            "status": n.status,
            "first_seen_commit": n.first_seen_commit,
        }
        for n in sorted(migrations, key=lambda n: n.first_seen_commit or "")
    ]
