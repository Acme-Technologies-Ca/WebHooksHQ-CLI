# WebHooksHQ CLI

Terminal-first access to your [WebHooksHQ](https://webhookshq.com) webhook dashboard. Capture, inspect, replay, and export webhooks — all from the command line.

## Install

```bash
pip install webhookshq
```

Requires Python 3.11+.

## Quick start

```bash
# Authenticate (saves API key to ~/.webhookshq/config.json)
webhookshq login

# List your projects
webhookshq projects

# Stream live events to your terminal
webhookshq listen -p my-project

# Inspect a specific event
webhookshq inspect evt_abc123

# Replay it to your local server
webhookshq replay evt_abc123 -u http://localhost:3000/webhook

# Export as a curl command
webhookshq export evt_abc123 -f curl
```

## Commands

| Command | Description |
|---------|-------------|
| `webhookshq login [--url URL]` | Authenticate and save API key |
| `webhookshq logout` | Clear stored credentials |
| `webhookshq whoami` | Show current auth status and email |
| `webhookshq projects` | List all projects with capture URLs |
| `webhookshq listen -p <project>` | Live SSE event stream with colored output |
| `webhookshq events -p <project>` | List recent events as a table |
| `webhookshq inspect <event_id>` | Print full event JSON (headers + body) |
| `webhookshq replay <event_id> -u <url>` | Replay event to a URL, show status + latency |
| `webhookshq timeline <stream_id> -u <url>` | Replay a full ordered stream with optional timing |
| `webhookshq export <event_id> -f <format>` | Export as `curl`, `python`, `node`, or `postman` |

## Configuration

Credentials are stored in `~/.webhookshq/config.json` (mode 0600):

```json
{
  "api_url": "https://api.webhookshq.com",
  "api_key": "whq_live_...",
  "email": "you@example.com"
}
```

By default, the CLI connects to `https://api.webhookshq.com`. Use `--url` during login to point to a self-hosted instance.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT
