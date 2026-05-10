from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

import yaml


class ConfigError(Exception):
    pass


@dataclass
class SystemConfig:
    name: str
    description: str = ""


@dataclass
class ActorConfig:
    id: str
    label: str


@dataclass
class ExternalSystemConfig:
    id: str
    label: str
    technology: str = ""


@dataclass
class ContainerConfig:
    id: str
    label: str
    technology: str = ""


@dataclass
class CommunicationConfig:
    from_id: str
    to_id: str
    description: str = ""


@dataclass
class ComponentMappingRule:
    path_pattern: str
    container: str
    component_type: str


@dataclass
class CKGConfig:
    system: SystemConfig
    actors: list[ActorConfig] = field(default_factory=list)
    external_systems: list[ExternalSystemConfig] = field(default_factory=list)
    containers: list[ContainerConfig] = field(default_factory=list)
    communications: list[CommunicationConfig] = field(default_factory=list)
    component_mapping: list[ComponentMappingRule] = field(default_factory=list)
    decisions_path: str = "docs/decisions"


def load_config(repo_root: str) -> CKGConfig:
    config_path = os.path.join(repo_root, "ckg.yaml")
    if not os.path.exists(config_path):
        raise ConfigError(f"ckg.yaml not found at {config_path}")

    with open(config_path, "r") as f:
        try:
            raw = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ConfigError(f"ckg.yaml is not valid YAML: {e}") from e

    if not isinstance(raw, dict):
        raise ConfigError("ckg.yaml must be a YAML mapping")

    return _parse_config(raw, config_path)


def _parse_config(raw: dict[str, Any], path: str) -> CKGConfig:
    if "system" not in raw:
        raise ConfigError(f"{path}: missing required key 'system'")

    system_raw = raw["system"]
    if not isinstance(system_raw, dict) or "name" not in system_raw:
        raise ConfigError(f"{path}: 'system' must have a 'name' field")
    system = SystemConfig(
        name=system_raw["name"],
        description=system_raw.get("description", ""),
    )

    actors = [
        ActorConfig(id=_require(a, "id", "actors entry", path), label=_require(a, "label", "actors entry", path))
        for a in raw.get("actors", [])
    ]

    external_systems = [
        ExternalSystemConfig(
            id=_require(e, "id", "external_systems entry", path),
            label=_require(e, "label", "external_systems entry", path),
            technology=e.get("technology", ""),
        )
        for e in raw.get("external_systems", [])
    ]

    containers = [
        ContainerConfig(
            id=_require(c, "id", "containers entry", path),
            label=_require(c, "label", "containers entry", path),
            technology=c.get("technology", ""),
        )
        for c in raw.get("containers", [])
    ]

    communications = [
        CommunicationConfig(
            from_id=_require(comm, "from", "communications entry", path),
            to_id=_require(comm, "to", "communications entry", path),
            description=comm.get("description", ""),
        )
        for comm in raw.get("communications", [])
    ]

    component_mapping = [
        ComponentMappingRule(
            path_pattern=_require(r, "path_pattern", "component_mapping entry", path),
            container=_require(r, "container", "component_mapping entry", path),
            component_type=_require(r, "component_type", "component_mapping entry", path),
        )
        for r in raw.get("component_mapping", [])
    ]

    decisions_path = raw.get("decisions_path", "docs/decisions")

    return CKGConfig(
        system=system,
        actors=actors,
        external_systems=external_systems,
        containers=containers,
        communications=communications,
        component_mapping=component_mapping,
        decisions_path=decisions_path,
    )


def _require(d: dict, key: str, context: str, path: str) -> str:
    if key not in d:
        raise ConfigError(f"{path}: {context} missing required key '{key}'")
    return d[key]
