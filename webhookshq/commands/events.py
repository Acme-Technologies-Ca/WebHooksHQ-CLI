from __future__ import annotations

from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from webhookshq import config
from webhookshq.client import WebHooksHQClient
from webhookshq.commands.projects import _require_auth

app = typer.Typer(help="List and inspect events")
console = Console()


@app.command("list")
def list_events(
    project: str = typer.Option(..., "--project", "-p", help="Project ID"),
    source: Optional[str] = typer.Option(None, "--source", "-s", help="Filter by source"),
    event_type: Optional[str] = typer.Option(None, "--type", "-t", help="Filter by event type"),
    limit: int = typer.Option(20, "--limit", "-n", help="Max events to show"),
):
    """List recent events for a project."""
    _require_auth()
    client = WebHooksHQClient()

    from webhookshq.commands.listen import _resolve_project_id
    project_id = _resolve_project_id(client, project)

    try:
        result = client.get(
            "/events",
            project_id=project_id,
            source=source,
            event_type=event_type,
            limit=limit,
        )
        event_list = result.get("data", [])
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)

    if not event_list:
        console.print("[dim]No events found.[/dim]")
        return

    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("ID", style="dim", width=10)
    table.add_column("Source", style="magenta")
    table.add_column("Event Type", style="cyan")
    table.add_column("Method", style="dim")
    table.add_column("Received", style="dim")

    for e in event_list:
        table.add_row(
            e["id"][:8] + "…",
            e.get("source") or "—",
            e.get("event_type") or "—",
            e.get("method", "POST"),
            (e.get("received_at") or "")[:19].replace("T", " "),
        )
    console.print(table)


@app.command("get")
def get_event(event_id: str = typer.Argument(..., help="Event ID")):
    """Show full event details."""
    _require_auth()
    client = WebHooksHQClient()
    try:
        event = client.get(f"/events/{event_id}")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)

    import json
    console.print_json(json.dumps(event, indent=2, default=str))
