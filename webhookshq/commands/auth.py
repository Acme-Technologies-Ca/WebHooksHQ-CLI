from __future__ import annotations

import typer
from rich.console import Console
from rich.prompt import Prompt

from webhookshq import config
from webhookshq.client import WebHooksHQClient

app = typer.Typer(help="Login and manage credentials")
console = Console()


@app.command()
def login(
    api_url: str = typer.Option(
        "https://api.webhookshq.com",
        "--url",
        "-u",
        help="WebHooksHQ API URL",
    )
):
    """Authenticate with a WebHooksHQ instance via email OTP."""
    config.set_value("api_url", api_url)

    console.print(f"[bold]WebHooksHQ[/bold] — connecting to [cyan]{api_url}[/cyan]")
    email = Prompt.ask("Email")

    try:
        client = WebHooksHQClient()
        client.request_otp(email)
        console.print("[dim]Check your email for a 6-digit code.[/dim]")
        code = Prompt.ask("OTP code")
        jwt_token = client.verify_otp(email, code)
        api_key = client.create_api_key("CLI", jwt_token)
        config.set_value("api_key", api_key)
        console.print("[green]✓[/green] Authenticated successfully")
    except Exception as e:
        console.print(f"[red]✗[/red] Login failed: {e}")
        raise typer.Exit(1)


@app.command()
def logout():
    """Clear stored credentials."""
    config.delete("access_token")
    config.delete("api_key")
    console.print("[green]✓[/green] Logged out")


@app.command()
def whoami():
    """Show current API URL and auth status."""
    url = config.get_api_url()
    token = config.get_token()
    console.print(f"API URL: [cyan]{url}[/cyan]")
    if token:
        console.print(f"Authenticated: [green]yes[/green] (api key: {token[:16]}…)")
    else:
        console.print("Authenticated: [red]no[/red] — run [bold]webhookshq login[/bold]")
