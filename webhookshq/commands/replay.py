from __future__ import annotations

import typer
from rich.console import Console

from webhookshq import config
from webhookshq.client import WebHooksHQClient
from webhookshq.commands.projects import _require_auth

app = typer.Typer(help="Replay events")
console = Console()


@app.command()
def replay(
    event_id: str = typer.Argument(..., help="Event ID to replay"),
    target_url: str = typer.Option(..., "--url", "-u", help="Target URL to replay to"),
):
    """Replay a single event to a target URL."""
    _require_auth()
    client = WebHooksHQClient()

    console.print(f"Replaying [cyan]{event_id[:8]}…[/cyan] → [bold]{target_url}[/bold]")
    try:
        result = client.post(f"/replay/{event_id}", {"target_url": target_url})
    except Exception as e:
        console.print(f"[red]✗[/red] Replay failed: {e}")
        raise typer.Exit(1)

    status = result.get("status", "unknown")
    http_status = result.get("http_status")
    latency = result.get("latency_ms")

    if status == "success":
        console.print(
            f"[green]✓[/green] Success — "
            f"HTTP [bold]{http_status}[/bold]"
            + (f" in {latency}ms" if latency else "")
        )
    else:
        console.print(
            f"[red]✗[/red] Failed — "
            f"HTTP [bold]{http_status}[/bold]"
            + (f" in {latency}ms" if latency else "")
        )
        raise typer.Exit(1)


@app.command()
def timeline(
    stream_id: str = typer.Argument(None, help="Stream tag to replay (alternative: use --start/--end)"),
    target_url: str = typer.Option(..., "--url", "-u", help="Target URL"),
    start: str = typer.Option(None, "--start", help="Start datetime (ISO 8601, e.g. 2026-05-25T13:00:00)"),
    end: str = typer.Option(None, "--end", help="End datetime (ISO 8601, e.g. 2026-05-25T14:00:00)"),
    project: str = typer.Option(None, "--project", "-p", help="Project key or ID (required with --start/--end)"),
    source: str = typer.Option(None, "--source", help="Filter by source (e.g. custom)"),
    event_type: str = typer.Option(None, "--event-type", help="Filter by event type"),
    preserve_timing: bool = typer.Option(False, "--preserve-timing", "-t", help="Preserve original timing gaps"),
):
    """Replay a full event timeline in order.

    Use a stream tag:   webhookshq timeline my-stream -u <url>
    Use a time range:   webhookshq timeline --start 2026-05-25T13:00 --end 2026-05-25T14:00 -p proj_xxx -u <url>
    """
    _require_auth()

    if not stream_id and not (start and end and project):
        console.print(
            "[red]Error:[/red] Provide either a STREAM_ID or all of --start, --end, --project"
        )
        raise typer.Exit(1)

    client = WebHooksHQClient()

    if stream_id:
        console.print(f"Starting timeline replay for stream [cyan]{stream_id}[/cyan] → [bold]{target_url}[/bold]")
        body: dict = {
            "stream_id": stream_id,
            "target_url": target_url,
            "preserve_timing": preserve_timing,
        }
    else:
        # Resolve project key to project_id
        try:
            projects = client.get("/projects")
        except Exception as e:
            console.print(f"[red]Error:[/red] Could not fetch projects: {e}")
            raise typer.Exit(1)

        matched = [
            p for p in projects
            if p.get("project_key") == project or p.get("id") == project or p.get("name") == project
        ]
        if not matched:
            console.print(f"[red]Error:[/red] Project {project!r} not found")
            raise typer.Exit(1)

        project_id = matched[0]["id"]
        console.print(
            f"Starting timeline replay for [cyan]{start}[/cyan] → [cyan]{end}[/cyan] → [bold]{target_url}[/bold]"
        )
        body = {
            "project_id": project_id,
            "start_time": start,
            "end_time": end,
            "target_url": target_url,
            "preserve_timing": preserve_timing,
        }
        if source:
            body["source"] = source
        if event_type:
            body["event_type"] = event_type

    try:
        session = client.post("/replay/timeline", body)
    except Exception as e:
        console.print(f"[red]✗[/red] Failed to start replay: {e}")
        raise typer.Exit(1)

    session_id = session["id"]
    total = session.get("total_events", "?")
    console.print(f"[green]✓[/green] Session [dim]{session_id[:8]}…[/dim] started — {total} events queued")
    console.print(f"[dim]Track progress:[/dim] webhookshq [bold]replay status[/bold] {session_id}")


@app.command()
def status(session_id: str = typer.Argument(..., help="Replay session ID")):
    """Check the status of a replay session."""
    _require_auth()
    client = WebHooksHQClient()
    try:
        session = client.get(f"/replay/sessions/{session_id}")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)

    s = session["status"]
    style = {"completed": "green", "running": "yellow", "failed": "red", "pending": "dim"}.get(s, "white")
    console.print(f"Status: [{style}]{s}[/{style}]")
    console.print(f"Progress: {session['completed_events']} / {session.get('total_events', '?')}")
    if session.get("completed_at"):
        console.print(f"Completed: {session['completed_at'][:19]}")
