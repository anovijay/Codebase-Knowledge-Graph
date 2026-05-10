from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any


_METADATA_FILE = "metadata.json"


def _metadata_path(ckg_dir: str) -> str:
    return os.path.join(ckg_dir, _METADATA_FILE)


def read_metadata(ckg_dir: str) -> dict[str, Any]:
    path = _metadata_path(ckg_dir)
    if not os.path.exists(path):
        return {}
    with open(path, "r") as f:
        return json.load(f)


def write_metadata(ckg_dir: str, data: dict[str, Any]) -> None:
    os.makedirs(ckg_dir, exist_ok=True)
    with open(_metadata_path(ckg_dir), "w") as f:
        json.dump(data, f, indent=2)


def update_last_sync(ckg_dir: str, commit_hash: str) -> None:
    data = read_metadata(ckg_dir)
    data["last_sync_at"] = datetime.now(timezone.utc).isoformat()
    data["last_sync_commit"] = commit_hash
    data["baseline_commit"] = commit_hash
    data["total_syncs"] = data.get("total_syncs", 0) + 1
    write_metadata(ckg_dir, data)
