from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class NodeSchema(BaseModel):
    key: str
    type: str
    label: Optional[str] = None
    status: str = "ACTIVE"
    subtype: Optional[str] = None
    description: Optional[str] = None
    first_seen_commit: Optional[str] = None
    last_seen_commit: Optional[str] = None
    attributes: Optional[Dict[str, Any]] = None


class DecisionRef(BaseModel):
    dr_key: str
    inherited_from: Optional[str] = None


class DecisionsBlock(BaseModel):
    direct: List[str] = []
    inherited: List[DecisionRef] = []


class NodeDetailSchema(NodeSchema):
    decisions: DecisionsBlock = DecisionsBlock()
    callers: List[str] = []
    callees: List[str] = []


class EdgeSchema(BaseModel):
    from_node: str
    to_node: str
    type: str


class C4NodeSchema(BaseModel):
    key: str
    type: str
    label: Optional[str] = None
    status: str = "ACTIVE"


class C4ViewSchema(BaseModel):
    level: int
    nodes: List[C4NodeSchema] = []
    edges: List[Dict[str, str]] = []


class HistoryEventSchema(BaseModel):
    commit_hash: str
    event_type: str
    release_version: Optional[str] = None
    recorded_at: Optional[str] = None


class LineageSchema(BaseModel):
    node: Optional[NodeSchema] = None
    events: List[HistoryEventSchema] = []
    decisions: DecisionsBlock = DecisionsBlock()


class DRSchema(BaseModel):
    key: str
    id: str
    title: Optional[str] = None
    status: str
    type: Optional[str] = None
    context: Optional[str] = None
    decision: Optional[str] = None
    consequences: Optional[str] = None
    affects: List[str] = []


class CreateDRRequest(BaseModel):
    title: str
    type: str = "Architecture"
    context: str = ""
    decision: str = ""
    consequences: str = ""
    affects: List[str] = []
    drives: Optional[str] = None
    supersedes: Optional[str] = None


class PatchDRRequest(BaseModel):
    status: str


class ReleaseSchema(BaseModel):
    version: str
    type: Optional[str] = None
    summary: Optional[str] = None
    breaking: bool = False
    released_at: Optional[str] = None
    drs_closed: List[str] = []
    drs_opened: List[str] = []


class SyncRunSchema(BaseModel):
    id: int
    status: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    commits_processed: int = 0
    nodes_added: int = 0
    nodes_modified: int = 0
    nodes_retired: int = 0
    error_message: Optional[str] = None


class SyncWarningSchema(BaseModel):
    sync_id: int
    commit_hash: Optional[str] = None
    warning: Optional[str] = None
    recorded_at: Optional[str] = None


class ContextSchema(BaseModel):
    system_name: str
    last_sync_at: Optional[str] = None
    active_dr_count: int = 0
    latest_release: Optional[str] = None
