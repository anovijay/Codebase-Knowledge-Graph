from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends

from ckg.api.deps import get_engine
from ckg.graph.engine import GraphEngine

router = APIRouter()


@router.get("/api/domain", response_model=List[Dict[str, Any]])
def get_domain(engine: GraphEngine = Depends(get_engine)):
    """Return all business_object nodes with their relationships."""
    biz_nodes = [n for n in engine.all_nodes() if n.type == "business_object"]
    result = []
    for node in biz_nodes:
        callers = engine.get_callers(node.key)
        callees = engine.get_callees(node.key)
        result.append({
            "key": node.key,
            "label": node.label,
            "status": node.status,
            "description": node.description,
            "related": [n.key for n in callers + callees],
        })
    return result
