from __future__ import annotations

import typer
from rich.console import Console

app = typer.Typer(
    name="webhookshq",
    help="WebHooksHQ — Webhook capture, replay, and routing CLI",
    no_args_is_help=True,
    rich_markup_mode="rich",
)

console = Console()

# ── Auth ──────────────────────────────────────────────────────────────────────

@app.command("login")
def login(
    api_url: str = typer.Option("http://localhost:8000", "--url", "-u", help="WebHooksHQ API URL"),
):
    """Authenticate with a WebHooksHQ instance."""
    from webhookshq.commands.auth import login as _login
    _login(api_url=api_url)


@app.command("logout")
def logout():
    """Clear stored credentials."""
    from webhookshq.commands.auth import logout as _logout
    _logout()


@app.command("whoami")
def whoami():
    """Show current auth status."""
    from webhookshq.commands.auth import whoami as _whoami
    _whoami()


# ── Projects ──────────────────────────────────────────────────────────────────

@app.command("projects")
def projects():
    """List all projects."""
    from webhookshq.commands.projects import list_projects
    list_projects()


# ── Live stream ───────────────────────────────────────────────────────────────

@app.command("listen")
def listen(
    project: str = typer.Option(..., "--project", "-p", help="Project ID or project key"),
    limit: int = typer.Option(0, "--limit", "-n", help="Stop after N events (0 = infinite)"),
):
    """Stream live webhook events to the terminal."""
    from webhookshq.commands.listen import listen as _listen
    _listen(project=project, limit=limit)


# ── Events ────────────────────────────────────────────────────────────────────

@app.command("events")
def events_list(
    project: str = typer.Option(..., "--project", "-p", help="Project ID"),
    source: str = typer.Option(None, "--source", "-s", help="Filter by source"),
    event_type: str = typer.Option(None, "--type", "-t", help="Filter by event type"),
    limit: int = typer.Option(20, "--limit", "-n", help="Max events"),
):
    """List recent events for a project."""
    from webhookshq.commands.events import list_events
    list_events(project=project, source=source, event_type=event_type, limit=limit)


@app.command("inspect")
def inspect(event_id: str = typer.Argument(..., help="Event ID")):
    """Show full event details."""
    from webhookshq.commands.events import get_event
    get_event(event_id=event_id)


# ── Replay ────────────────────────────────────────────────────────────────────

_replay_app = typer.Typer(help="Replay events to a target URL", no_args_is_help=True)


@_replay_app.command("event")
def replay_event_cmd(
    event_id: str = typer.Argument(..., help="Event ID to replay"),
    target_url: str = typer.Option(..., "--url", "-u", help="Target URL"),
):
    """Replay a single event to a target URL."""
    from webhookshq.commands.replay import replay
    replay(event_id=event_id, target_url=target_url)


@_replay_app.command("status")
def replay_status_cmd(
    session_id: str = typer.Argument(..., help="Replay session ID"),
):
    """Check the status of a timeline replay session."""
    from webhookshq.commands.replay import status
    status(session_id=session_id)


app.add_typer(_replay_app, name="replay")


@app.command("timeline")
def timeline_cmd(
    stream_id: str = typer.Argument(None, help="Stream ID"),
    target_url: str = typer.Option(..., "--url", "-u", help="Target URL"),
    preserve_timing: bool = typer.Option(False, "--preserve-timing", help="Preserve timing gaps"),
    start: str = typer.Option(None, "--start", help="Start datetime ISO 8601"),
    end: str = typer.Option(None, "--end", help="End datetime ISO 8601"),
    project: str = typer.Option(None, "--project", "-p", help="Project key or ID"),
    source: str = typer.Option(None, "--source", help="Filter by source"),
    event_type: str = typer.Option(None, "--event-type", help="Filter by event type"),
):
    """Replay a full event timeline in order."""
    from webhookshq.commands.replay import timeline
    timeline(
        stream_id=stream_id,
        target_url=target_url,
        preserve_timing=preserve_timing,
        start=start,
        end=end,
        project=project,
        source=source,
        event_type=event_type,
    )


# ── Export ────────────────────────────────────────────────────────────────────

@app.command("export")
def export_cmd(
    event_id: str = typer.Argument(..., help="Event ID"),
    format: str = typer.Option("curl", "--format", "-f", help="Format: curl | python | node | postman"),
):
    """Export an event as a code snippet."""
    from webhookshq.commands.export import export
    export(event_id=event_id, format=format)


if __name__ == "__main__":
    app()
