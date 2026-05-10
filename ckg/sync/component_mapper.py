from __future__ import annotations

import fnmatch
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class ComponentAssignment:
    container: str
    component_type: str


def assign_component(
    file_path: str,
    component_mapping: List,
) -> Optional[ComponentAssignment]:
    """Walk component_mapping rules and return the first matching assignment."""
    for rule in component_mapping:
        if fnmatch.fnmatch(file_path, rule.path_pattern):
            return ComponentAssignment(
                container=rule.container,
                component_type=rule.component_type,
            )
    return None
