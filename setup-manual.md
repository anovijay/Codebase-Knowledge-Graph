# CKG Setup Manual

CKG (Codebase Knowledge Graph) builds a living graph of your codebase from structured
commit messages. This guide covers adding CKG to an existing project.

---

## Prerequisites

- Python 3.10+
- An existing git repository
- Claude Code (for AI-assisted commit generation)

---

## Step 1 — Install

```bash
pip install ckg
```

Verify:

```bash
ckg --version
```

---

## Step 2 — Create `ckg.yaml`

Place `ckg.yaml` at the repo root. This file defines your system architecture at the
C4 L1/L2 level. It is the only manual configuration step.

```yaml
system:
  name: MyApp
  description: E-commerce platform

actors:
  - id: customer
    label: Customer

external_systems:
  - id: stripe
    label: Stripe
    technology: REST API

containers:
  - id: api
    label: API Service
    technology: FastAPI
  - id: worker
    label: Background Worker
    technology: Celery

component_mapping:
  - path_pattern: "src/api/**"
    container: api
    component_type: router
  - path_pattern: "src/workers/**"
    container: worker
    component_type: task_handler
```

### `ckg.yaml` field reference

| Field | Required | Description |
|---|---|---|
| `system.name` | yes | Display name for the top-level system node |
| `system.description` | yes | One-line description |
| `actors[].id` | yes | Machine identifier (used in natural keys) |
| `actors[].label` | yes | Display name |
| `external_systems[].id` | yes | Machine identifier |
| `external_systems[].label` | yes | Display name |
| `external_systems[].technology` | no | e.g. `REST API`, `gRPC` |
| `containers[].id` | yes | Machine identifier |
| `containers[].label` | yes | Display name |
| `containers[].technology` | no | e.g. `FastAPI`, `PostgreSQL` |
| `component_mapping[].path_pattern` | yes | Glob pattern matched against file paths |
| `component_mapping[].container` | yes | Must match a `containers[].id` |
| `component_mapping[].component_type` | yes | Logical component name within the container |

`component_mapping` is optional. When present, CKG automatically assigns code nodes to
components based on their file path during sync.

---

## Step 3 — Initialise

```bash
ckg init
```

This command:
- Validates `ckg.yaml`
- Creates `.ckg/` with a SQLite database
- Inserts L1/L2 nodes (system, actors, external systems, containers)
- Writes `.ckg-schema.md` — the commit message reference for Claude
- Sets the baseline to the current `HEAD` commit

**Commits before this point are not synced.** The graph builds forward from init.
To backfill important pre-existing nodes, see [Backfilling existing nodes](#backfilling-existing-nodes).

---

## Step 4 — Update `.gitignore`

The `.ckg/` directory contains local graph data and should not be committed.

```bash
echo ".ckg/" >> .gitignore
```

---

## Step 5 — Wire up Claude

Add the following line to your project's `CLAUDE.md` (create it at the repo root if
it does not exist):

```
@.ckg-schema.md
```

This instructs Claude Code to load the commit schema on every session. Once added,
developers can generate compliant commit messages with:

```
Commit the changes. Generate the commit message per .ckg-schema.md — include all touched nodes and any added/removed edges.
```

---

## Step 6 — Start syncing

After accumulating commits with `ckg:` blocks, run:

```bash
ckg sync
```

This walks all unprocessed commits since the baseline and updates the graph.
Run it manually, on a git hook, or in CI after each merge.

---

## Step 7 — View the UI

From your repo root (after `ckg init` and at least one `ckg sync`):

```bash
ckg ui --repo /path/to/your/project
```

Then open **http://localhost:8000** in a browser.

Options:
- `--repo` defaults to the current directory, so if you're already in the project root `ckg ui` works.
- `--api-port` to use a different port: `ckg ui --api-port 9000`

The UI serves the React app and the API from the same process — no separate dev server needed.

### Troubleshooting

Uvicorn logs are printed directly to the terminal where `ckg ui` is running. Check there first.

Common issues:

| Symptom | Cause | Fix |
|---|---|---|
| `CKG not initialised` error | `.ckg/ckg.db` not found at `--repo` path | Run `ckg init --repo <path>` first |
| UI loads but all panels empty | No synced commits yet | Run `ckg sync --repo <path>` |
| `address already in use` | Port 8000 is taken | Use `--api-port 9000` |
| `500 Internal Server Error` on `/api/context` | SQLite thread conflict (old install) | Upgrade: `pip install -U ckg` |
| Blank page, no JS errors | `dist/` not bundled in install | Reinstall: `pip install -e .` from the CKG source repo |

To get more verbose server output, set the log level before starting:

```bash
UVICORN_LOG_LEVEL=debug ckg ui --repo .
```

---

## Backfilling existing nodes

Existing history is intentionally ignored — retrofitting commit messages is impractical.
To bring important pre-existing nodes into the graph, create a single backfill commit
immediately after `ckg init`:

```
chore: backfill core nodes into CKG

ckg:
  type: chore
  nodes:
    - type: table
      name: orders
      action: added
      description: Core order ledger
    - type: table
      name: users
      action: added
    - type: class
      file: src/api/orders.py
      name: OrderHandler
      action: added
    - type: business_object
      name: Order
      action: added
      description: Represents a placed customer order
```

Declare only the nodes that matter for architecture-level understanding. Fine-grained
function-level backfill is rarely worth the effort.

---

## Day-to-day workflow

1. Make code changes.
2. Stage the files: `git add <files>`
3. Ask Claude to commit:
   ```
   Commit the changes. Generate the commit message per .ckg-schema.md — include all touched nodes and any added/removed edges.
   ```
4. Review the generated `ckg:` block before confirming.
5. Run `ckg sync` to ingest (or let CI handle it).

---

## Commit schema quick reference

See `.ckg-schema.md` (generated by `ckg init`) for the full schema, all node types,
edge types, and worked examples.

Key rules:
- Every node touched in the commit must appear in the `nodes` list with the correct `action`.
- Every new or removed relationship must appear in the `edges` list.
- Commits without a `ckg:` block are skipped silently during sync.
- Use `ckg-release:` (not `ckg:`) for version release commits.
