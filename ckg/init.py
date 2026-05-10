from __future__ import annotations

import os
import sqlite3

import click
import git

from ckg import __version__
from ckg.config.loader import load_config, ConfigError
from ckg.config.metadata import write_metadata
from ckg.graph.edges import EdgeType
from ckg.graph.keys import serialize_key
from ckg.graph.nodes import NodeType
from ckg.graph.storage import init_db, upsert_node, upsert_edge

_CKG_DIR = ".ckg"
_DB_FILE = "ckg.db"
_SCHEMA_FILE = ".ckg-schema.md"

_SCHEMA_TEMPLATE = """\
# CKG Commit Message Schema

Every commit that changes code must include a `ckg:` YAML block in the commit body.
This block is the authoritative, machine-readable record of what the commit touched.
CKG reads these blocks during `ckg sync` to build and update the knowledge graph.

---

## Block Structure

```
<conventional-commit-header>

<optional human-readable body>

ckg:
  type: feat|fix|refactor|chore|docs|test
  nodes:
    - type: <node-type>
      file: <relative-file-path>        # omit for no-file types (see table below)
      class: <class-name>               # only for methods — functions inside a class
      name: <display name>
      qualifier: <key qualifier>        # omit if name is sufficient (see Natural Key section)
      action: added|modified|retired
      description: <optional one-line>  # recommended for business_object, task, external_service
  edges:
    - from:
        type: <node-type>
        file: <file-path>
        class: <class-name>             # if applicable
        name: <name>
      to:
        type: <node-type>
        file: <file-path>
        class: <class-name>             # if applicable
        name: <name>
      type: <edge-type>
      action: added|removed
  dr: <dr-id>                           # optional — links commit to a Decision Record
```

---

## Release Block

Use `ckg-release:` instead of `ckg:` for version release commits.

```
chore: release vX.Y.Z

ckg-release:
  version: X.Y.Z
  type: major|minor|patch
  summary: "One-line description of what this release delivers"
  breaking: false
  drs_closed: ["dr-0001"]   # optional — Decision Records resolved by this release
  drs_opened: ["dr-0002"]   # optional — Decision Records introduced by this release
```

---

## Node Types

| Type | File required? | Qualifier (the key suffix after the second `|`) |
|---|---|---|
| `module` | yes | module name |
| `file` | yes | *(empty — file path is the identity)* |
| `class` | yes | class name |
| `function` | yes | `ClassName.method_name` for methods; function name for top-level |
| `endpoint` | yes | `METHOD /route` e.g. `POST /orders` |
| `constant` | yes | constant name |
| `variable` | yes | variable name |
| `library` | **no** | library/package name |
| `config` | yes | config key or section name |
| `external_service` | **no** | service name |
| `task` | **no** | task/job name |
| `business_object` | **no** | domain object name |
| `table` | **no** | table name |
| `view` | **no** | view name |
| `migration` | yes | migration file or name |

No-file types must omit the `file:` field entirely (not set it to empty string).

---

## Edge Types

| Edge | Meaning |
|---|---|
| `CALLS` | Function/method invokes another function/method |
| `IMPORTS` | Module or file imports another module or file |
| `INHERITS` | Class extends/inherits from another class |
| `EXPOSES` | Container or component exposes an endpoint |
| `VALIDATES` | Function validates a business object or input |
| `REFERENCES` | Node reads from or writes to a table or external resource |
| `IMPLEMENTS` | Class or function implements an interface or business object |
| `USES` | Actor or system uses another system (C4 L1) |
| `DEPENDS_ON` | System depends on an external service (C4 L1) |
| `COMMUNICATES_WITH` | Container communicates with another container (C4 L2) |
| `HOSTED_IN` | Component is hosted inside a container (C4 L3) |
| `CONTAINS` | Component contains a code node (C4 L4) |
| `SHAPED_BY` | Node was influenced by a Decision Record |
| `DRIVES` | Decision Record drives a node |
| `SUPERSEDES` | Decision Record supersedes an older Decision Record |

---

## Natural Key Format

Keys are stored as `type|file|qualifier`. You never write keys directly in commit
messages — CKG derives them from the `type`, `file`, and `class`/`name` fields.

Reference examples:
- Method on a class: `function|src/api/orders.py|OrderHandler.create_order`
- Top-level function: `function|src/utils.py|parse_date`
- Endpoint: `endpoint|src/api/orders.py|POST /orders`
- Table (no file): `table||orders`
- Business object (no file): `business_object||Order`
- Library (no file): `library||stripe`

---

## Examples

### Adding new nodes and edges

```
feat: add order creation endpoint

ckg:
  type: feat
  nodes:
    - type: endpoint
      file: src/api/orders.py
      name: POST /orders
      action: added
      description: Creates a new order and persists it to the database
    - type: function
      file: src/api/orders.py
      class: OrderHandler
      name: create_order
      action: added
    - type: table
      name: orders
      action: added
  edges:
    - from:
        type: endpoint
        file: src/api/orders.py
        name: POST /orders
      to:
        type: function
        file: src/api/orders.py
        class: OrderHandler
        name: create_order
      type: CALLS
      action: added
    - from:
        type: function
        file: src/api/orders.py
        class: OrderHandler
        name: create_order
      to:
        type: table
        name: orders
      type: REFERENCES
      action: added
```

### Modifying existing nodes and retiring old ones

```
refactor: extract validation into OrderValidator

ckg:
  type: refactor
  nodes:
    - type: class
      file: src/validators.py
      name: OrderValidator
      action: added
    - type: function
      file: src/validators.py
      class: OrderValidator
      name: validate
      action: added
    - type: function
      file: src/api/orders.py
      class: OrderHandler
      name: create_order
      action: modified
    - type: function
      file: src/api/orders.py
      name: _validate_order_inline
      action: retired
  edges:
    - from:
        type: function
        file: src/api/orders.py
        class: OrderHandler
        name: create_order
      to:
        type: function
        file: src/validators.py
        class: OrderValidator
        name: validate
      type: CALLS
      action: added
```

### Linking a commit to a Decision Record

```
fix: switch auth tokens to short-lived JWTs

Reduces session hijack risk by lowering token TTL from 30 days to 15 minutes.

ckg:
  type: fix
  dr: dr-0003
  nodes:
    - type: function
      file: src/auth/tokens.py
      name: issue_token
      action: modified
    - type: config
      file: src/settings.py
      name: JWT_EXPIRY_SECONDS
      action: added
  edges:
    - from:
        type: function
        file: src/auth/tokens.py
        name: issue_token
      to:
        type: config
        file: src/settings.py
        name: JWT_EXPIRY_SECONDS
      type: REFERENCES
      action: added
```

### Removing an edge without retiring a node

```
refactor: decouple order handler from stripe client

ckg:
  type: refactor
  nodes:
    - type: function
      file: src/api/orders.py
      class: OrderHandler
      name: create_order
      action: modified
  edges:
    - from:
        type: function
        file: src/api/orders.py
        class: OrderHandler
        name: create_order
      to:
        type: external_service
        name: stripe
      type: CALLS
      action: removed
```

### Release commit

```
chore: release v1.2.0

ckg-release:
  version: 1.2.0
  type: minor
  summary: "Order creation API with JWT auth and validator extraction"
  breaking: false
  drs_closed: ["dr-0003"]
  drs_opened: []
```

---

## Rules

1. **Every node touched must appear.** If a function is modified, it must be in `nodes`
   with `action: modified`. Omitting it causes silent graph drift.

2. **Every new or removed relationship must appear in `edges`.** Adding a `CALLS`
   relationship without declaring it means the edge never exists in the graph.

3. **`action: retired` does not mean deleted from the codebase.** It signals that the
   node is logically decommissioned. CKG marks it `RETIRED` and stops tracking it.

4. **Commits without a `ckg:` block are skipped silently.** They appear in git history
   but contribute nothing to the graph. Use this intentionally for merge commits,
   version bumps, and CI config changes that don't affect the logical model.

5. **The `ckg:` block must be exhaustive for the nodes it declares.** Partial edge
   declarations (listing a node but not the edges it gained/lost) cause drift.

6. **`dr:` links a commit to an existing Decision Record.** CKG creates a `SHAPED_BY`
   edge from every node in the commit to that DR. The DR must already exist (created
   via `ckg dr create`).

7. **No-file types never have a `file:` field.** Including an empty `file: ""` is valid
   YAML but the field should be omitted entirely for clarity.
"""


def run_init(repo_root: str) -> None:
    config_path = os.path.join(repo_root, "ckg.yaml")

    config = None
    if os.path.exists(config_path):
        config = load_config(repo_root)

    ckg_dir = os.path.join(repo_root, _CKG_DIR)
    os.makedirs(ckg_dir, exist_ok=True)

    db_path = os.path.join(ckg_dir, _DB_FILE)
    init_db(db_path)

    try:
        repo = git.Repo(repo_root)
        baseline_commit = repo.head.commit.hexsha
    except (git.InvalidGitRepositoryError, git.exc.GitCommandError, ValueError):
        baseline_commit = None

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        if config:
            _insert_l1_l2_nodes(conn, config)
        conn.commit()
    finally:
        conn.close()

    write_metadata(ckg_dir, {
        "tool_version": __version__,
        "baseline_commit": baseline_commit,
        "last_sync_at": None,
        "total_syncs": 0,
    })

    schema_path = os.path.join(repo_root, _SCHEMA_FILE)
    with open(schema_path, "w") as f:
        f.write(_SCHEMA_TEMPLATE)

    _check_gitignore(repo_root)

    click.echo(f"CKG initialised.")
    click.echo(f"  Database: {db_path}")
    click.echo(f"  Schema:   {schema_path}")
    click.echo(f"  Baseline: {baseline_commit or '(no git history)'}")
    click.echo(f"")
    click.echo(f"  Add @.ckg-schema.md to your CLAUDE.md to enable structured commits.")

    if config:
        node_count = _count_l1_l2(config)
        click.echo(f"  L1/L2 nodes inserted: {node_count}")
    else:
        click.echo(f"  No ckg.yaml found — graph is empty. Use the UI to build your architecture.")


def _insert_l1_l2_nodes(conn: sqlite3.Connection, config) -> None:
    system_key = serialize_key(NodeType.SYSTEM, "", config.system.name)
    upsert_node(conn, {
        "key": system_key,
        "type": NodeType.SYSTEM,
        "label": config.system.name,
        "description": config.system.description,
        "status": "ACTIVE",
    })

    for actor in config.actors:
        actor_key = serialize_key(NodeType.ACTOR, "", actor.id)
        upsert_node(conn, {
            "key": actor_key,
            "type": NodeType.ACTOR,
            "label": actor.label,
            "status": "ACTIVE",
        })
        upsert_edge(conn, {
            "from_node": actor_key,
            "to_node": system_key,
            "type": EdgeType.USES,
        })

    for ext in config.external_systems:
        ext_key = serialize_key(NodeType.EXTERNAL_SERVICE, "", ext.id)
        upsert_node(conn, {
            "key": ext_key,
            "type": NodeType.EXTERNAL_SERVICE,
            "label": ext.label,
            "status": "ACTIVE",
            "attributes": {"technology": ext.technology} if ext.technology else None,
        })
        upsert_edge(conn, {
            "from_node": system_key,
            "to_node": ext_key,
            "type": EdgeType.DEPENDS_ON,
        })

    container_keys: dict[str, str] = {}
    for container in config.containers:
        container_key = serialize_key(NodeType.CONTAINER, "", container.id)
        container_keys[container.id] = container_key
        upsert_node(conn, {
            "key": container_key,
            "type": NodeType.CONTAINER,
            "label": container.label,
            "status": "ACTIVE",
            "attributes": {"technology": container.technology} if container.technology else None,
        })
        upsert_edge(conn, {
            "from_node": system_key,
            "to_node": container_key,
            "type": EdgeType.CONTAINS,
        })

    ext_keys: dict[str, str] = {e.id: serialize_key(NodeType.EXTERNAL_SERVICE, "", e.id) for e in config.external_systems}

    for comm in config.communications:
        from_key = container_keys.get(comm.from_id) or ext_keys.get(comm.from_id)
        to_key = container_keys.get(comm.to_id) or ext_keys.get(comm.to_id)
        if from_key and to_key:
            upsert_edge(conn, {
                "from_node": from_key,
                "to_node": to_key,
                "type": EdgeType.COMMUNICATES_WITH,
                "attributes": {"description": comm.description} if comm.description else None,
            })


def _count_l1_l2(config) -> int:
    return (
        1  # system
        + len(config.actors)
        + len(config.external_systems)
        + len(config.containers)
    )


def _check_gitignore(repo_root: str) -> None:
    gitignore_path = os.path.join(repo_root, ".gitignore")
    if os.path.exists(gitignore_path):
        with open(gitignore_path) as f:
            content = f.read()
        if ".ckg" not in content:
            click.echo("  Warning: .ckg/ is not in .gitignore — add it to avoid committing local graph data.")
    else:
        click.echo("  Warning: no .gitignore found — create one and add .ckg/")
