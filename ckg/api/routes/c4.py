from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends

from ckg.api.deps import get_engine
from ckg.api.schemas import C4NodeSchema, C4ViewSchema
from ckg.graph.engine import GraphEngine
from ckg.query.c4 import get_c4_view

router = APIRouter()


def _to_schema(view) -> C4ViewSchema:
    return C4ViewSchema(
        level=view.level,
        nodes=[C4NodeSchema(key=n.key, type=n.type, label=n.label, status=n.status) for n in view.nodes],
        edges=[{"from": f, "to": t, "type": et} for f, t, et in view.edges],
    )


@router.get("/api/c4", response_model=C4ViewSchema)
def get_c4(level: int = 2, engine: GraphEngine = Depends(get_engine)):
    view = get_c4_view(engine, level)
    return _to_schema(view)


@router.get("/api/c4/node/{node_key:path}", response_model=C4ViewSchema)
def get_c4_node(node_key: str, level: int = 3, engine: GraphEngine = Depends(get_engine)):
    view = get_c4_view(engine, level, node_key)
    return _to_schema(view)
