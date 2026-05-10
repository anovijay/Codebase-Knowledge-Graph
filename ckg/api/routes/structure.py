from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException

from ckg.api.deps import get_db, get_engine
from ckg.api.schemas import DecisionsBlock, DecisionRef, NodeDetailSchema
from ckg.graph.engine import GraphEngine

router = APIRouter()


@router.get("/api/structure", response_model=List[Dict[str, Any]])
def get_structure(engine: GraphEngine = Depends(get_engine)):
    """Return a tree of nodes from containers downward."""
    containers = [n for n in engine.all_nodes() if n.type == "container"]
    result = []
    for container in containers:
        children = engine.get_children(container.key)
        result.append({
            "key": container.key,
            "type": container.type,
            "label": container.label,
            "status": container.status,
            "children": [
                {"key": c.key, "type": c.type, "label": c.label, "status": c.status}
                for c in children
            ],
        })
    return result


@router.get("/api/structure/{node_key:path}", response_model=NodeDetailSchema)
def get_node_detail(node_key: str, engine: GraphEngine = Depends(get_engine)):
    node = engine.get_node(node_key)
    if node is None:
        raise HTTPException(status_code=404, detail=f"Node not found: {node_key}")

    direct_drs = engine.get_direct_drs(node_key)
    inherited_drs = engine.get_inherited_drs(node_key)

    return NodeDetailSchema(
        key=node.key,
        type=node.type,
        label=node.label,
        status=node.status,
        subtype=node.subtype,
        description=node.description,
        first_seen_commit=node.first_seen_commit,
        last_seen_commit=node.last_seen_commit,
        attributes=node.attributes,
        callers=[n.key for n in engine.get_callers(node_key)],
        callees=[n.key for n in engine.get_callees(node_key)],
        decisions=DecisionsBlock(
            direct=[n.key for n in direct_drs],
            inherited=[DecisionRef(dr_key=d.dr_key, inherited_from=d.inherited_from) for d in inherited_drs],
        ),
    )
