from __future__ import annotations

from typing import Literal

import typer
from rich.console import Console
from rich.syntax import Syntax

from webhookshq import config
from webhookshq.client import WebHooksHQClient
from webhookshq.commands.projects import _require_auth

app = typer.Typer(help="Export events as code snippets")
console = Console()

FORMAT_MAP = {"curl": "bash", "python": "python", "node": "javascript", "postman": "json"}


@app.command()
def export(
    event_id: str = typer.Argument(..., help="Event ID to export"),
    format: str = typer.Option("curl", "--format", "-f", help="Format: curl | python | node | postman"),
):
    """Export an event as a code snippet."""
    _require_auth()
    if format not in ("curl", "python", "node", "postman"):
        console.print("[red]Invalid format.[/red] Choose: curl | python | node | postman")
        raise typer.Exit(1)

    client = WebHooksHQClient()
    try:
        result = client.get(f"/events/{event_id}/export", format=format)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)

    code = result.get("code", "")
    if isinstance(code, dict):
        import json
        code = json.dumps(code, indent=2)

    lang = FORMAT_MAP.get(format, "bash")
    console.print(Syntax(code, lang, theme="monokai", line_numbers=False))
