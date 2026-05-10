from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import click

from ckg.config.loader import load_config
from ckg.config.metadata import read_metadata, update_last_sync
from ckg.graph.edges import EdgeType
from ckg.graph.keys import build_key_from_commit_node, serialize_key
from ckg.graph.nodes import NodeType
from ckg.graph.storage import (
    add_sync_warning,
    complete_sync,
    delete_edge,
    fail_sync,
    insert_commit,
    insert_commit_change,
    insert_node_history,
    insert_release,
    open_sync,
    retire_node,
    upsert_edge,
    upsert_node,
)
from ckg.sync.component_mapper import assign_component
from ckg.sync.git_reader import get_commits_since, get_tags
from ckg.sync.message_parser import ParseError, extract_ckg_block, extract_release_block

_CKG_DIR = ".ckg"
_DB_FILE = "ckg.db"


def run_sync(repo_root: str) -> None:
    ckg_dir = os.path.join(repo_root, _CKG_DIR)
    db_path = os.path.join(ckg_dir, _DB_FILE)

    if not os.path.exists(db_path):
        raise click.ClickException("CKG not initialised — run 'ckg init' first")

    config = load_config(repo_root)
    metadata = read_metadata(ckg_dir)
    baseline_commit = metadata.get("baseline_commit")

    commits = get_commits_since(repo_root, baseline_commit)
    if not commits:
        click.echo("Nothing to sync — already up to date.")
        return

    tags = get_tags(repo_root)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys=ON")

    sync_id = open_sync(conn)
    stats: Dict[str, Any] = {
        "commits_processed": 0,
        "commits_skipped": 0,
        "nodes_added": 0,
        "nodes_modified": 0,
        "nodes_retired": 0,
        "releases_recorded": 0,
        "to_commit": commits[-1].hash if commits else baseline_commit,
    }

    # Track which commits have been processed for RELEASED_IN population
    processed_commits: list[str] = []

    try:
        for commit in commits:
            # Check if already processed
            existing = conn.execute(
                "SELECT hash FROM commits WHERE hash = ?", (commit.hash,)
            ).fetchone()
            if existing:
                stats["commits_skipped"] += 1
                continue

            release_block: Optional[dict] = None
            ckg_block: Optional[dict] = None

            try:
                release_block = extract_release_block(commit.message)
                ckg_block = extract_ckg_block(commit.message)
            except ParseError as e:
                add_sync_warning(conn, sync_id, commit.hash, str(e))

            has_ckg = bool(release_block or ckg_block)

            insert_commit(conn, {
                "hash": commit.hash,
                "message": commit.message,
                "author": commit.author,
                "timestamp": commit.timestamp,
                "has_ckg": has_ckg,
            })

            if release_block is not None:
                _process_release(conn, commit, release_block, tags, processed_commits, stats)

            if ckg_block is not None:
                _process_ckg_block(conn, commit, ckg_block, config, sync_id, stats)

            if not has_ckg:
                add_sync_warning(conn, sync_id, commit.hash, "No ckg: or ckg-release: block")
                stats["commits_skipped"] += 1
            else:
                stats["commits_processed"] += 1
                processed_commits.append(commit.hash)

            conn.commit()

        complete_sync(conn, sync_id, stats)
        update_last_sync(ckg_dir, stats["to_commit"])

    except Exception as e:
        conn.rollback()
        fail_sync(conn, sync_id, str(e))
        conn.close()
        raise
    finally:
        conn.close()

    click.echo(
        f"Sync complete: {stats['commits_processed']} commits, "
        f"{stats['nodes_added']} added, {stats['nodes_modified']} modified, "
        f"{stats['nodes_retired']} retired, {stats['releases_recorded']} releases."
    )
    if stats["commits_skipped"]:
        click.echo(f"  Skipped (no ckg block): {stats['commits_skipped']}")


def _process_ckg_block(
    conn: sqlite3.Connection,
    commit,
    block: dict,
    config,
    sync_id: int,
    stats: Dict[str, Any],
) -> None:
    for node_dict in block.get("nodes", []):
        if not isinstance(node_dict, dict):
            continue
        try:
            node_key = build_key_from_commit_node(node_dict)
        except (KeyError, ValueError):
            continue

        action = node_dict.get("action", "modified")

        if action == "added":
            upsert_node(conn, {
                "key": node_key,
                "type": node_dict["type"],
                "label": node_dict.get("name"),
                "description": node_dict.get("description"),
                "status": "ACTIVE",
                "first_seen_commit": commit.hash,
                "last_seen_commit": commit.hash,
            })
            insert_node_history(conn, node_key, commit.hash, "CREATED",
                                attributes_before=None,
                                attributes_after={"description": node_dict.get("description")})
            insert_commit_change(conn, commit.hash, node_key, "added", sync_id)
            stats["nodes_added"] += 1

        elif action == "modified":
            upsert_node(conn, {
                "key": node_key,
                "type": node_dict["type"],
                "label": node_dict.get("name"),
                "description": node_dict.get("description"),
                "status": "ACTIVE",
                "last_seen_commit": commit.hash,
            })
            insert_node_history(conn, node_key, commit.hash, "MODIFIED",
                                attributes_before=None,
                                attributes_after={"description": node_dict.get("description")})
            insert_commit_change(conn, commit.hash, node_key, "modified", sync_id)
            stats["nodes_modified"] += 1

        elif action == "retired":
            retire_node(conn, node_key, commit.hash)
            insert_node_history(conn, node_key, commit.hash, "RETIRED",
                                attributes_before=None, attributes_after=None)
            insert_commit_change(conn, commit.hash, node_key, "retired", sync_id)
            stats["nodes_retired"] += 1

        # Component mapping for added/modified file-bearing nodes
        if action in ("added", "modified"):
            file_path = node_dict.get("file", "")
            if file_path and config.component_mapping:
                assignment = assign_component(file_path, config.component_mapping)
                if assignment:
                    container_key = serialize_key(NodeType.CONTAINER, "", assignment.container)
                    component_key = serialize_key(
                        NodeType.COMPONENT, "", f"{assignment.container}.{assignment.component_type}"
                    )
                    upsert_node(conn, {
                        "key": component_key,
                        "type": NodeType.COMPONENT.value,
                        "label": assignment.component_type,
                        "status": "ACTIVE",
                    })
                    upsert_edge(conn, {
                        "from_node": component_key,
                        "to_node": container_key,
                        "type": EdgeType.HOSTED_IN,
                    })
                    upsert_edge(conn, {
                        "from_node": component_key,
                        "to_node": node_key,
                        "type": EdgeType.CONTAINS,
                    })

    for edge_dict in block.get("edges", []):
        try:
            from_key = build_key_from_commit_node(edge_dict["from"])
            to_key = build_key_from_commit_node(edge_dict["to"])
        except (KeyError, ValueError):
            continue

        edge_action = edge_dict.get("action", "added")
        edge_type = edge_dict.get("type", "")

        if edge_action == "added":
            upsert_edge(conn, {"from_node": from_key, "to_node": to_key, "type": edge_type})
        elif edge_action == "removed":
            delete_edge(conn, from_key, to_key, edge_type)

    dr_id = block.get("dr")
    if dr_id:
        dr_key = serialize_key(NodeType.DECISION_RECORD, "", dr_id)
        for node_dict in block.get("nodes", []):
            try:
                node_key = build_key_from_commit_node(node_dict)
                upsert_edge(conn, {"from_node": node_key, "to_node": dr_key, "type": EdgeType.SHAPED_BY})
            except (KeyError, ValueError):
                continue


def _process_release(
    conn: sqlite3.Connection,
    commit,
    block: dict,
    tags: Dict[str, str],
    processed_commits: list[str],
    stats: Dict[str, Any],
) -> None:
    version = str(block.get("version", ""))
    git_tag = tags.get(commit.hash)

    if not git_tag:
        # Allow release recording even without a tag but flag the mismatch
        pass

    release_node_key = serialize_key(NodeType.RELEASE, "", version)
    upsert_node(conn, {
        "key": release_node_key,
        "type": NodeType.RELEASE.value,
        "label": f"v{version}",
        "status": "ACTIVE",
        "first_seen_commit": commit.hash,
        "last_seen_commit": commit.hash,
    })

    insert_release(conn, {
        "version": version,
        "commit_hash": commit.hash,
        "git_tag": git_tag,
        "type": block.get("type"),
        "summary": block.get("summary"),
        "breaking": block.get("breaking", False),
        "drs_closed": block.get("drs_closed") or [],
        "drs_opened": block.get("drs_opened") or [],
        "released_at": commit.timestamp,
    })

    stats["releases_recorded"] += 1
