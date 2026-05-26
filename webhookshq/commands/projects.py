from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from webhookshq import config
from webhookshq.client import WebHooksHQClient

app = typer.Typer(help="Manage projects")
console = Console()


def _require_auth():
    if not config.is_authenticated():
        console.print("[red]Not logged in.[/red] Run [bold]webhookshq login[/bold] first.")
        raise typer.Exit(1)


@app.command("list")
def list_projects():
    """List all projects."""
    _require_auth()
    try:
        client = WebHooksHQClient()
        projects = client.get("/projects")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)

    if not projects:
        console.print("[dim]No projects found. Create one in the dashboard.[/dim]")
        return

    table = Table(title="Projects", show_header=True, header_style="bold cyan")
    table.add_column("Name", style="bold")
    table.add_column("Key", style="cyan dim")
    table.add_column("Webhook URL", style="dim")
    table.add_column("Created", style="dim")

    base = config.get_api_url()
    for p in projects:
        table.add_row(
            p["name"],
            p["project_key"],
            p.get("webhook_url") or f"{base}/in/{p['project_key']}",
            p["created_at"][:10],
        )
    console.print(table)
