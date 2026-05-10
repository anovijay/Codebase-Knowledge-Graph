from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

import yaml


class ParseError(Exception):
    pass


_CKG_PATTERN = re.compile(r"^ckg:\n((?:[ \t].+\n?)*)", re.MULTILINE)
_RELEASE_PATTERN = re.compile(r"^ckg-release:\n((?:[ \t].+\n?)*)", re.MULTILINE)

_VALID_NODE_TYPES = {
    "module", "file", "class", "function", "endpoint", "constant", "variable",
    "library", "config", "external_service", "task", "business_object",
    "table", "view", "migration",
}
_VALID_ACTIONS = {"added", "modified", "retired"}
_VALID_EDGE_ACTIONS = {"added", "removed"}


def extract_ckg_block(message: str) -> Optional[Dict[str, Any]]:
    match = _CKG_PATTERN.search(message)
    if not match:
        return None
    block_text = "ckg:\n" + match.group(1)
    try:
        parsed = yaml.safe_load(block_text)
    except yaml.YAMLError as e:
        raise ParseError(f"Malformed ckg: block: {e}") from e
    if not isinstance(parsed, dict) or "ckg" not in parsed:
        raise ParseError("ckg: block parsed but 'ckg' key missing")
    return parsed["ckg"]


def extract_release_block(message: str) -> Optional[Dict[str, Any]]:
    match = _RELEASE_PATTERN.search(message)
    if not match:
        return None
    block_text = "ckg-release:\n" + match.group(1)
    try:
        parsed = yaml.safe_load(block_text)
    except yaml.YAMLError as e:
        raise ParseError(f"Malformed ckg-release: block: {e}") from e
    if not isinstance(parsed, dict) or "ckg-release" not in parsed:
        raise ParseError("ckg-release: block parsed but key missing")
    return parsed["ckg-release"]


def validate_ckg_block(block: Dict[str, Any]) -> List[str]:
    errors: List[str] = []

    if "type" not in block:
        errors.append("missing 'type' field")

    for i, node in enumerate(block.get("nodes", [])):
        if not isinstance(node, dict):
            errors.append(f"nodes[{i}] is not a mapping")
            continue
        if "type" not in node:
            errors.append(f"nodes[{i}] missing 'type'")
        elif node["type"] not in _VALID_NODE_TYPES:
            errors.append(f"nodes[{i}] unknown type: {node['type']!r}")
        if "name" not in node:
            errors.append(f"nodes[{i}] missing 'name'")
        if "action" not in node:
            errors.append(f"nodes[{i}] missing 'action'")
        elif node["action"] not in _VALID_ACTIONS:
            errors.append(f"nodes[{i}] invalid action: {node['action']!r}")

    for i, edge in enumerate(block.get("edges", [])):
        if not isinstance(edge, dict):
            errors.append(f"edges[{i}] is not a mapping")
            continue
        if "from" not in edge:
            errors.append(f"edges[{i}] missing 'from'")
        if "to" not in edge:
            errors.append(f"edges[{i}] missing 'to'")
        if "type" not in edge:
            errors.append(f"edges[{i}] missing 'type'")
        if "action" not in edge:
            errors.append(f"edges[{i}] missing 'action'")
        elif edge["action"] not in _VALID_EDGE_ACTIONS:
            errors.append(f"edges[{i}] invalid action: {edge['action']!r}")

    return errors
