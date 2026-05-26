# Changelog

All notable changes to the WebHooksHQ CLI will be documented in this file.

## [0.1.0] — Unreleased

### Added
- `webhookshq login` — authenticate and save API key to `~/.webhookshq/config.json`
- `webhookshq logout` — clear stored credentials
- `webhookshq whoami` — show current auth status
- `webhookshq projects` — list all projects with capture URLs
- `webhookshq listen -p <project>` — live SSE event stream with Rich output
- `webhookshq events -p <project>` — list recent events as a table
- `webhookshq inspect <event_id>` — print full event JSON (headers + body)
- `webhookshq replay <event_id> -u <url>` — replay event to a URL
- `webhookshq timeline <stream_id> -u <url>` — replay full ordered stream
- `webhookshq export <event_id> -f <format>` — export as curl, python, node, or postman
