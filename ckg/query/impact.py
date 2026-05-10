from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from ckg.graph.engine import GraphEngine, InheritedDR, Node


@dataclass
class ImpactResult:
    node: Optional[Node]
    callers: List[Node] = field(default_factory=list)
    callers_depth2: List[Node] = field(default_factory=list)
    parent_containers: List[Node] = field(default_factory=list)
    importers: List[Node] = field(default_factory=list)
    direct_drs: List[Node] = field(default_factory=list)
    inherited_drs: List[InheritedDR] = field(default_factory=list)


def impact_analysis(engine: GraphEngine, node_key: str, depth: int = 2) -> ImpactResult:
    node = engine.get_node(node_key)
    if node is None:
        return ImpactResult(node=None)

    callers = engine.get_callers(node_key)
    callers_depth2: List[Node] = []
    if depth >= 2:
        seen = {node_key} | {n.key for n in callers}
        for caller in callers:
            for c2 in engine.get_callers(caller.key):
                if c2.key not in seen:
                    callers_depth2.append(c2)
                    seen.add(c2.key)

    parent_containers: List[Node] = []
    current = node_key
    while True:
        parent = engine.get_parent(current)
        if parent is None:
            break
        parent_containers.append(parent)
        current = parent.key

    importers = engine.get_importers(node_key)
    direct_drs = engine.get_direct_drs(node_key)
    inherited_drs = engine.get_inherited_drs(node_key)

    return ImpactResult(
        node=node,
        callers=callers,
        callers_depth2=callers_depth2,
        parent_containers=parent_containers,
        importers=importers,
        direct_drs=direct_drs,
        inherited_drs=inherited_drs,
    )
