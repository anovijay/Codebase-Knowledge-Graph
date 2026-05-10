from __future__ import annotations

from enum import Enum


NO_FILE_TYPES = {"table", "business_object", "library", "external_service", "system", "actor", "container", "component"}


def _str(v) -> str:
    return v.value if isinstance(v, Enum) else str(v)


def serialize_key(node_type, file: str, qualifier: str) -> str:
    """Produce the canonical natural key: type|file|qualifier."""
    return f"{_str(node_type)}|{file}|{qualifier}"


def parse_key(key: str) -> tuple[str, str, str]:
    """Parse a natural key back into (type, file, qualifier)."""
    parts = key.split("|", 2)
    if len(parts) != 3:
        raise ValueError(f"Invalid node key format: {key!r}")
    return parts[0], parts[1], parts[2]


def build_key_from_commit_node(node_dict: dict) -> str:
    """
    Build a natural key from a node entry in a ckg: commit block.

    node_dict keys:
      type, name, file (optional), qualifier (optional),
      class (optional — for methods), method (optional), route (optional), http_method (optional)
    """
    node_type = node_dict["type"]
    file = node_dict.get("file", "")

    if node_type in NO_FILE_TYPES:
        file = ""

    qualifier = _build_qualifier(node_type, node_dict)
    return serialize_key(node_type, file, qualifier)


def _build_qualifier(node_type: str, node_dict: dict) -> str:
    if node_type == "function":
        parent_class = node_dict.get("class")
        name = node_dict.get("name", node_dict.get("qualifier", ""))
        if parent_class:
            return f"{parent_class}.{name}"
        return name

    if node_type == "endpoint":
        http_method = node_dict.get("http_method", node_dict.get("method", ""))
        route = node_dict.get("route", node_dict.get("name", ""))
        return f"{http_method} {route}"

    # For all other types: use qualifier if present, else name
    return node_dict.get("qualifier", node_dict.get("name", ""))
