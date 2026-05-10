from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _edge_id(from_node: str, to_node: str, edge_type: str) -> str:
    raw = f"{from_node}|{to_node}|{edge_type}"
    return hashlib.sha1(raw.encode()).hexdigest()


def init_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript("""
            PRAGMA journal_mode=WAL;
            PRAGMA foreign_keys=ON;

            CREATE TABLE IF NOT EXISTS nodes (
                key                 TEXT PRIMARY KEY,
                type                TEXT NOT NULL,
                label               TEXT,
                status              TEXT DEFAULT 'ACTIVE',
                subtype             TEXT,
                description         TEXT,
                first_seen_commit   TEXT,
                last_seen_commit    TEXT,
                attributes          JSON,
                created_at          TIMESTAMP,
                updated_at          TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS edges (
                id          TEXT PRIMARY KEY,
                type        TEXT NOT NULL,
                from_node   TEXT,
                to_node     TEXT,
                attributes  JSON,
                created_at  TIMESTAMP,
                UNIQUE (from_node, to_node, type)
            );

            CREATE TABLE IF NOT EXISTS commits (
                hash        TEXT PRIMARY KEY,
                message     TEXT,
                author      TEXT,
                timestamp   TIMESTAMP,
                has_ckg     INTEGER
            );

            CREATE TABLE IF NOT EXISTS node_history (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                node_key            TEXT REFERENCES nodes(key),
                commit_hash         TEXT REFERENCES commits(hash),
                event_type          TEXT,
                attributes_before   JSON,
                attributes_after    JSON,
                recorded_at         TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS commit_changes (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                commit_hash  TEXT REFERENCES commits(hash),
                node_key     TEXT,
                change_type  TEXT,
                sync_id      INTEGER REFERENCES syncs(id)
            );

            CREATE TABLE IF NOT EXISTS syncs (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                status              TEXT,
                started_at          TIMESTAMP,
                completed_at        TIMESTAMP,
                from_commit         TEXT,
                to_commit           TEXT,
                commits_processed   INTEGER DEFAULT 0,
                commits_skipped     INTEGER DEFAULT 0,
                nodes_added         INTEGER DEFAULT 0,
                nodes_modified      INTEGER DEFAULT 0,
                nodes_retired       INTEGER DEFAULT 0,
                releases_recorded   INTEGER DEFAULT 0,
                error_message       TEXT
            );

            CREATE TABLE IF NOT EXISTS sync_warnings (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                sync_id      INTEGER REFERENCES syncs(id),
                commit_hash  TEXT,
                warning      TEXT,
                recorded_at  TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS releases (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                version     TEXT NOT NULL,
                commit_hash TEXT REFERENCES commits(hash),
                git_tag     TEXT,
                type        TEXT,
                summary     TEXT,
                breaking    INTEGER DEFAULT 0,
                drs_closed  JSON,
                drs_opened  JSON,
                released_at TIMESTAMP
            );
        """)
        conn.commit()
    finally:
        conn.close()


def upsert_node(conn: sqlite3.Connection, node: dict[str, Any]) -> None:
    now = _now()
    conn.execute("""
        INSERT INTO nodes (key, type, label, status, subtype, description,
                           first_seen_commit, last_seen_commit, attributes, created_at, updated_at)
        VALUES (:key, :type, :label, :status, :subtype, :description,
                :first_seen_commit, :last_seen_commit, :attributes, :created_at, :updated_at)
        ON CONFLICT(key) DO UPDATE SET
            label            = excluded.label,
            status           = excluded.status,
            subtype          = COALESCE(excluded.subtype, subtype),
            description      = COALESCE(excluded.description, description),
            last_seen_commit = excluded.last_seen_commit,
            attributes       = COALESCE(excluded.attributes, attributes),
            updated_at       = excluded.updated_at
    """, {
        "key": node["key"],
        "type": node["type"],
        "label": node.get("label"),
        "status": node.get("status", "ACTIVE"),
        "subtype": node.get("subtype"),
        "description": node.get("description"),
        "first_seen_commit": node.get("first_seen_commit"),
        "last_seen_commit": node.get("last_seen_commit"),
        "attributes": json.dumps(node.get("attributes")) if node.get("attributes") else None,
        "created_at": node.get("created_at", now),
        "updated_at": now,
    })


def retire_node(conn: sqlite3.Connection, key: str, commit_hash: str) -> None:
    conn.execute("""
        UPDATE nodes SET status = 'RETIRED', last_seen_commit = ?, updated_at = ?
        WHERE key = ?
    """, (commit_hash, _now(), key))


def upsert_edge(conn: sqlite3.Connection, edge: dict[str, Any]) -> None:
    edge_id = _edge_id(edge["from_node"], edge["to_node"], edge["type"])
    conn.execute("""
        INSERT OR IGNORE INTO edges (id, type, from_node, to_node, attributes, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        edge_id,
        edge["type"],
        edge["from_node"],
        edge["to_node"],
        json.dumps(edge.get("attributes")) if edge.get("attributes") else None,
        _now(),
    ))


def delete_edge(conn: sqlite3.Connection, from_node: str, to_node: str, edge_type: str) -> None:
    conn.execute("""
        DELETE FROM edges WHERE from_node = ? AND to_node = ? AND type = ?
    """, (from_node, to_node, edge_type))


def insert_commit(conn: sqlite3.Connection, commit: dict[str, Any]) -> None:
    conn.execute("""
        INSERT OR IGNORE INTO commits (hash, message, author, timestamp, has_ckg)
        VALUES (:hash, :message, :author, :timestamp, :has_ckg)
    """, {
        "hash": commit["hash"],
        "message": commit.get("message"),
        "author": commit.get("author"),
        "timestamp": commit.get("timestamp"),
        "has_ckg": int(commit.get("has_ckg", False)),
    })


def insert_node_history(
    conn: sqlite3.Connection,
    node_key: str,
    commit_hash: str,
    event_type: str,
    attributes_before: Optional[dict] = None,
    attributes_after: Optional[dict] = None,
) -> None:
    conn.execute("""
        INSERT INTO node_history (node_key, commit_hash, event_type, attributes_before, attributes_after, recorded_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        node_key,
        commit_hash,
        event_type,
        json.dumps(attributes_before) if attributes_before else None,
        json.dumps(attributes_after) if attributes_after else None,
        _now(),
    ))


def insert_commit_change(
    conn: sqlite3.Connection,
    commit_hash: str,
    node_key: str,
    change_type: str,
    sync_id: int,
) -> None:
    conn.execute("""
        INSERT INTO commit_changes (commit_hash, node_key, change_type, sync_id)
        VALUES (?, ?, ?, ?)
    """, (commit_hash, node_key, change_type, sync_id))


def open_sync(conn: sqlite3.Connection) -> int:
    cur = conn.execute("""
        INSERT INTO syncs (status, started_at) VALUES ('in_progress', ?)
    """, (_now(),))
    conn.commit()
    return cur.lastrowid


def complete_sync(conn: sqlite3.Connection, sync_id: int, stats: dict[str, Any]) -> None:
    conn.execute("""
        UPDATE syncs SET
            status            = 'completed',
            completed_at      = ?,
            to_commit         = ?,
            commits_processed = ?,
            commits_skipped   = ?,
            nodes_added       = ?,
            nodes_modified    = ?,
            nodes_retired     = ?,
            releases_recorded = ?
        WHERE id = ?
    """, (
        _now(),
        stats.get("to_commit"),
        stats.get("commits_processed", 0),
        stats.get("commits_skipped", 0),
        stats.get("nodes_added", 0),
        stats.get("nodes_modified", 0),
        stats.get("nodes_retired", 0),
        stats.get("releases_recorded", 0),
        sync_id,
    ))
    conn.commit()


def fail_sync(conn: sqlite3.Connection, sync_id: int, error: str) -> None:
    conn.execute("""
        UPDATE syncs SET status = 'failed', completed_at = ?, error_message = ?
        WHERE id = ?
    """, (_now(), error, sync_id))
    conn.commit()


def add_sync_warning(
    conn: sqlite3.Connection, sync_id: int, commit_hash: str, warning: str
) -> None:
    conn.execute("""
        INSERT INTO sync_warnings (sync_id, commit_hash, warning, recorded_at)
        VALUES (?, ?, ?, ?)
    """, (sync_id, commit_hash, warning, _now()))


def insert_release(conn: sqlite3.Connection, release: dict[str, Any]) -> None:
    conn.execute("""
        INSERT INTO releases (version, commit_hash, git_tag, type, summary, breaking,
                              drs_closed, drs_opened, released_at)
        VALUES (:version, :commit_hash, :git_tag, :type, :summary, :breaking,
                :drs_closed, :drs_opened, :released_at)
    """, {
        "version": release["version"],
        "commit_hash": release.get("commit_hash"),
        "git_tag": release.get("git_tag"),
        "type": release.get("type"),
        "summary": release.get("summary"),
        "breaking": int(release.get("breaking", False)),
        "drs_closed": json.dumps(release.get("drs_closed") or []),
        "drs_opened": json.dumps(release.get("drs_opened") or []),
        "released_at": release.get("released_at", _now()),
    })
