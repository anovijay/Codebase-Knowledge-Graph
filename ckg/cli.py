import os

import click

from ckg import __version__


@click.group()
@click.version_option(__version__)
def main():
    """Codebase Knowledge Graph — build and query your repo's knowledge graph."""


@main.command()
@click.option("--repo", default=None, help="Path to the repository root (default: current directory).")
def init(repo):
    """Initialise CKG for this repository."""
    from ckg.init import run_init
    from ckg.config.loader import ConfigError
    repo_root = repo or os.getcwd()
    try:
        run_init(repo_root)
    except ConfigError as e:
        raise click.ClickException(str(e))


@main.group(invoke_without_command=True)
@click.option("--force", is_flag=True, help="Re-process all commits from baseline.")
@click.option("--repo", default=None, help="Path to the repository root.")
@click.pass_context
def sync(ctx, force, repo):
    """Sync the graph from new git commits."""
    if ctx.invoked_subcommand is None:
        from ckg.sync.runner import run_sync
        repo_root = repo or os.getcwd()
        run_sync(repo_root)


@sync.command("history")
@click.option("--repo", default=None, help="Path to the repository root.")
def sync_history(repo):
    """Show past sync runs."""
    import sqlite3
    from ckg.config.metadata import read_metadata
    repo_root = repo or os.getcwd()
    db_path = os.path.join(repo_root, ".ckg", "ckg.db")
    if not os.path.exists(db_path):
        raise click.ClickException("CKG not initialised — run 'ckg init' first")
    conn = sqlite3.connect(db_path)
    rows = conn.execute(
        "SELECT id, status, started_at, commits_processed, nodes_added, error_message "
        "FROM syncs ORDER BY id DESC LIMIT 20"
    ).fetchall()
    conn.close()
    if not rows:
        click.echo("No sync history.")
        return
    click.echo(f"{'ID':<6} {'Status':<12} {'Started':<25} {'Commits':>8} {'Added':>7} {'Error'}")
    click.echo("-" * 72)
    for row in rows:
        click.echo(f"{row[0]:<6} {row[1]:<12} {(row[2] or '')[:24]:<25} {row[3] or 0:>8} {row[4] or 0:>7}  {row[5] or ''}")


@main.command()
@click.option("--repo", default=None, help="Path to the repository root.")
def status(repo):
    """Show last sync time and node counts."""
    import sqlite3
    from ckg.config.metadata import read_metadata
    repo_root = repo or os.getcwd()
    ckg_dir = os.path.join(repo_root, ".ckg")
    db_path = os.path.join(ckg_dir, "ckg.db")
    if not os.path.exists(db_path):
        raise click.ClickException("CKG not initialised — run 'ckg init' first")
    meta = read_metadata(ckg_dir)
    conn = sqlite3.connect(db_path)
    total_nodes = conn.execute("SELECT COUNT(*) FROM nodes WHERE status='ACTIVE'").fetchone()[0]
    total_edges = conn.execute("SELECT COUNT(*) FROM edges").fetchone()[0]
    conn.close()
    click.echo(f"Last sync:   {meta.get('last_sync_at') or 'never'}")
    click.echo(f"Active nodes: {total_nodes}")
    click.echo(f"Edges:        {total_edges}")


@main.command()
@click.option("--port", default=None, type=int, help="Reserved for future HTTP transport (no-op).")
@click.option("--repo", default=None, help="Path to the repository root.")
def serve(port, repo):
    """Start the MCP server (stdio transport)."""
    from ckg.mcp.server import start_server
    repo_root = repo or os.getcwd()
    try:
        start_server(repo_root, port=port)
    except RuntimeError as e:
        raise click.ClickException(str(e))


@main.command()
@click.option("--api-port", default=8000, show_default=True, help="Port for the FastAPI server.")
@click.option("--repo", default=None, help="Path to the repository root.")
def ui(api_port, repo):
    """Start the UI server (API + React app on a single port)."""
    import uvicorn
    from ckg.api.server import create_app
    repo_root = repo or os.getcwd()
    db_path = os.path.join(repo_root, ".ckg", "ckg.db")
    if not os.path.exists(db_path):
        raise click.ClickException("CKG not initialised — run 'ckg init' first")
    create_app(db_path)
    click.echo(f"CKG UI running at http://localhost:{api_port}")
    uvicorn.run("ckg.api.server:app", host="127.0.0.1", port=api_port, reload=False)


@main.group()
def query():
    """Query the knowledge graph."""


@query.command("impact")
@click.argument("node_key")
@click.option("--repo", default=None, help="Path to the repository root.")
def query_impact(node_key, repo):
    """Show impact analysis for a node."""
    import sqlite3
    from ckg.graph.engine import GraphEngine
    from ckg.query.impact import impact_analysis
    repo_root = repo or os.getcwd()
    db_path = os.path.join(repo_root, ".ckg", "ckg.db")
    if not os.path.exists(db_path):
        raise click.ClickException("CKG not initialised")
    engine = GraphEngine.load(db_path)
    result = impact_analysis(engine, node_key)
    if result.node is None:
        click.echo(f"Node not found: {node_key}")
        return
    click.echo(f"Node: {result.node.key} [{result.node.type}] ({result.node.status})")
    click.echo(f"Callers (depth 1): {[n.key for n in result.callers]}")
    click.echo(f"Callers (depth 2): {[n.key for n in result.callers_depth2]}")
    click.echo(f"Parent containers: {[n.key for n in result.parent_containers]}")
    click.echo(f"Direct DRs: {[n.key for n in result.direct_drs]}")
    click.echo(f"Inherited DRs: {[(d.dr_key, d.inherited_from) for d in result.inherited_drs]}")


@query.command("view")
@click.option("--level", type=click.Choice(["1", "2", "3", "4"]), required=True)
@click.argument("node_key", required=False)
@click.option("--repo", default=None, help="Path to the repository root.")
def query_view(level, node_key, repo):
    """Show C4 architecture view."""
    from ckg.graph.engine import GraphEngine
    from ckg.query.c4 import get_c4_view
    repo_root = repo or os.getcwd()
    db_path = os.path.join(repo_root, ".ckg", "ckg.db")
    if not os.path.exists(db_path):
        raise click.ClickException("CKG not initialised")
    engine = GraphEngine.load(db_path)
    view = get_c4_view(engine, int(level), node_key)
    click.echo(f"C4 Level {level} — {len(view.nodes)} nodes, {len(view.edges)} edges")
    for n in view.nodes:
        click.echo(f"  [{n.type}] {n.key}")


@query.command("lineage")
@click.argument("node_key")
@click.option("--repo", default=None, help="Path to the repository root.")
def query_lineage(node_key, repo):
    """Show change lineage for a node."""
    import sqlite3
    from ckg.graph.engine import GraphEngine
    from ckg.query.lineage import get_lineage
    repo_root = repo or os.getcwd()
    db_path = os.path.join(repo_root, ".ckg", "ckg.db")
    if not os.path.exists(db_path):
        raise click.ClickException("CKG not initialised")
    engine = GraphEngine.load(db_path)
    conn = sqlite3.connect(db_path)
    try:
        result = get_lineage(engine, conn, node_key)
    finally:
        conn.close()
    if result.node is None:
        click.echo(f"Node not found: {node_key}")
        return
    click.echo(f"Lineage for {node_key}:")
    for event in result.events:
        click.echo(f"  {event.event_type} @ {event.commit_hash[:8]}"
                   + (f" (released in {event.release_version})" if event.release_version else ""))


@query.group("dr")
def query_dr():
    """Decision record queries."""


@query_dr.command("list")
@click.option("--repo", default=None, help="Path to the repository root.")
def dr_list(repo):
    """List all decision records."""
    import sqlite3
    from ckg.query.dr import list_decisions
    repo_root = repo or os.getcwd()
    db_path = os.path.join(repo_root, ".ckg", "ckg.db")
    if not os.path.exists(db_path):
        raise click.ClickException("CKG not initialised")
    conn = sqlite3.connect(db_path)
    drs = list_decisions(conn)
    conn.close()
    if not drs:
        click.echo("No decision records.")
        return
    for dr in drs:
        click.echo(f"  {dr.key} [{dr.status}] {dr.label or ''}")


@query_dr.command("show")
@click.argument("dr_id")
@click.option("--repo", default=None, help="Path to the repository root.")
def dr_show(dr_id, repo):
    """Show a decision record."""
    import sqlite3
    from ckg.graph.engine import GraphEngine
    from ckg.query.dr import get_decision
    repo_root = repo or os.getcwd()
    db_path = os.path.join(repo_root, ".ckg", "ckg.db")
    if not os.path.exists(db_path):
        raise click.ClickException("CKG not initialised")
    engine = GraphEngine.load(db_path)
    conn = sqlite3.connect(db_path)
    try:
        detail = get_decision(engine, conn, dr_id)
    finally:
        conn.close()
    if detail.node is None:
        click.echo(f"DR not found: {dr_id}")
        return
    click.echo(f"DR: {detail.node.key} [{detail.node.status}]")
    click.echo(f"  Linked nodes: {[n.key for n in detail.directly_linked]}")


@main.command()
@click.option("--format", "fmt", type=click.Choice(["mermaid", "json"]), default="json", show_default=True)
@click.option("--level", default=2, show_default=True, help="C4 level for Mermaid export.")
@click.option("--repo", default=None, help="Path to the repository root.")
def export(fmt, level, repo):
    """Export the graph."""
    import json as _json
    import sqlite3
    from ckg.graph.engine import GraphEngine
    from ckg.export.mermaid import export_mermaid
    from ckg.export.json_export import export_json
    repo_root = repo or os.getcwd()
    db_path = os.path.join(repo_root, ".ckg", "ckg.db")
    if not os.path.exists(db_path):
        raise click.ClickException("CKG not initialised")
    if fmt == "mermaid":
        engine = GraphEngine.load(db_path)
        click.echo(export_mermaid(engine, level=level))
    else:
        conn = sqlite3.connect(db_path)
        try:
            data = export_json(conn)
        finally:
            conn.close()
        click.echo(_json.dumps(data, indent=2))
