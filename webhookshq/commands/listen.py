from __future__ import annotations

import typer
from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.text import Text

from webhookshq import config
from webhookshq.client import WebHooksHQClient
from webhookshq.commands.projects import _require_auth

app = typer.Typer(help="Stream live events")
console = Console()

SOURCE_STYLES = {
    "stripe": "bold magenta",
    "github": "bold white",
    "shopify": "bold green",
    "twilio": "bold red",
    "slack": "bold yellow",
    "linear": "bold blue",
    "custom": "bold orange3",
}


@app.command()
def listen(
    project: str = typer.Option(..., "--project", "-p", help="Project ID or project key"),
    limit: int = typer.Option(0, "--limit", "-n", help="Stop after N events (0 = infinite)"),
):
    """Stream live webhook events to the terminal."""
    _require_auth()

    # Resolve project_id if project key given
    client = WebHooksHQClient()
    project_id = _resolve_project_id(client, project)

    console.print(f"[bold cyan]WebHooksHQ[/bold cyan] listening on project [bold]{project_id}[/bold]…")
    console.print("[dim]Press Ctrl+C to stop[/dim]\n")

    count = 0
    try:
        for event in client.stream_events(project_id):
            source = event.get("source", "custom")
            style = SOURCE_STYLES.get(source, "bold")
            event_type = event.get("event_type") or "—"
            method = event.get("method", "POST")
            eid = event.get("id", "")[:8]
            ts = (event.get("received_at") or "")[:19].replace("T", " ")

            console.print(
                f"[{style}]{source:10}[/{style}] "
                f"[cyan]{event_type:40}[/cyan] "
                f"[dim]{method:6}[/dim] "
                f"[dim]{eid}…  {ts}[/dim]"
            )
            count += 1
            if limit and count >= limit:
                break
    except KeyboardInterrupt:
        console.print(f"\n[dim]Stopped. Received {count} events.[/dim]")


def _resolve_project_id(client: WebHooksHQClient, identifier: str) -> str:
    """If identifier looks like a UUID, return it. Otherwise look up by project_key."""
    import re
    if re.match(r"^[0-9a-f-]{36}$", identifier):
        return identifier
    projects = client.get("/projects")
    for p in projects:
        if p["project_key"] == identifier or p["name"].lower() == identifier.lower():
            return p["id"]
    console.print(f"[red]Project not found:[/red] {identifier}")
    raise typer.Exit(1)
