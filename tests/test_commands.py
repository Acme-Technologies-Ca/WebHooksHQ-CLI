"""
CLI command tests using Typer's CliRunner and unittest.mock.

All tests patch WebHooksHQClient methods so no live server is needed.
"""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from webhookshq.main import app

runner = CliRunner()


# ── Auth commands ──────────────────────────────────────────────────────────────


class TestLogin:
    def test_login_success(self, tmp_path):
        with patch("webhookshq.commands.auth.WebHooksHQClient") as MockClient, \
             patch("webhookshq.commands.auth.config") as mock_cfg, \
             patch("webhookshq.commands.auth.Prompt") as MockPrompt:

            MockPrompt.ask.side_effect = ["user@example.com", "123456"]
            mock_client = MockClient.return_value
            mock_client.request_otp.return_value = None
            mock_client.verify_otp.return_value = "jwt_abc"
            mock_client.create_api_key.return_value = "hk_live_testkey"

            result = runner.invoke(app, ["login", "--url", "http://localhost:8000"])

        assert result.exit_code == 0
        mock_client.request_otp.assert_called_once_with("user@example.com")
        mock_client.verify_otp.assert_called_once_with("user@example.com", "123456")
        mock_client.create_api_key.assert_called_once_with("CLI", "jwt_abc")
        mock_cfg.set_value.assert_any_call("api_key", "hk_live_testkey")

    def test_login_failure_bad_otp(self, tmp_path):
        with patch("webhookshq.commands.auth.WebHooksHQClient") as MockClient, \
             patch("webhookshq.commands.auth.config") as mock_cfg, \
             patch("webhookshq.commands.auth.Prompt") as MockPrompt:

            MockPrompt.ask.side_effect = ["bad@bad.com", "000000"]
            mock_client = MockClient.return_value
            mock_client.request_otp.return_value = None
            mock_client.verify_otp.side_effect = Exception("400 Bad Request")

            result = runner.invoke(app, ["login"])

        assert result.exit_code != 0

    def test_login_failure_request_otp(self, tmp_path):
        with patch("webhookshq.commands.auth.WebHooksHQClient") as MockClient, \
             patch("webhookshq.commands.auth.config") as mock_cfg, \
             patch("webhookshq.commands.auth.Prompt") as MockPrompt:

            MockPrompt.ask.side_effect = ["rate@limited.com"]
            mock_client = MockClient.return_value
            mock_client.request_otp.side_effect = Exception("429 Too Many Requests")

            result = runner.invoke(app, ["login"])

        assert result.exit_code != 0


class TestLogout:
    def test_logout_clears_config(self):
        with patch("webhookshq.commands.auth.config") as mock_cfg:
            result = runner.invoke(app, ["logout"])

        assert result.exit_code == 0
        assert mock_cfg.delete.call_count == 2


class TestWhoami:
    def test_whoami_authenticated(self):
        with patch("webhookshq.commands.auth.config") as mock_cfg, \
             patch("webhookshq.commands.auth.WebHooksHQClient") as MockClient:

            mock_cfg.is_authenticated.return_value = True
            mock_cfg.get.side_effect = lambda k: "user@example.com" if k == "email" else None

            mock_client = MockClient.return_value
            mock_client.get.return_value = {"email": "user@example.com", "id": "abc123"}

            result = runner.invoke(app, ["whoami"])

        assert result.exit_code == 0

    def test_whoami_not_authenticated(self):
        with patch("webhookshq.commands.auth.config") as mock_cfg:
            mock_cfg.is_authenticated.return_value = False
            mock_cfg.get_token.return_value = None
            mock_cfg.get_api_url.return_value = "http://localhost:8000"
            result = runner.invoke(app, ["whoami"])

        # Should show "no" auth status
        assert result.exit_code == 0
        assert "no" in result.output.lower()


# ── Projects command ───────────────────────────────────────────────────────────


class TestProjects:
    def test_projects_list(self):
        with patch("webhookshq.commands.projects._require_auth"), \
             patch("webhookshq.commands.projects.WebHooksHQClient") as MockClient:

            mock_client = MockClient.return_value
            mock_client.get.return_value = [
                {
                    "id": "abc",
                    "name": "My Project",
                    "project_key": "proj_test123",
                    "webhook_url": "http://localhost:8000/in/proj_test123",
                    "created_at": "2025-01-01T00:00:00Z",
                }
            ]

            result = runner.invoke(app, ["projects"])

        assert result.exit_code == 0
        assert "My Project" in result.output

    def test_projects_empty(self):
        with patch("webhookshq.commands.projects._require_auth"), \
             patch("webhookshq.commands.projects.WebHooksHQClient") as MockClient:

            mock_client = MockClient.return_value
            mock_client.get.return_value = []

            result = runner.invoke(app, ["projects"])

        assert result.exit_code == 0
        assert "No projects" in result.output or result.output.strip() != ""


# ── Events command ─────────────────────────────────────────────────────────────


class TestEvents:
    def _sample_events(self):
        return {
            "data": [
                {
                    "id": "evt_" + "a" * 28,
                    "source": "github",
                    "event_type": "push",
                    "method": "POST",
                    "received_at": "2025-01-01T12:00:00Z",
                }
            ],
            "next_cursor": None,
        }

    def test_events_list(self):
        with patch("webhookshq.commands.events._require_auth"), \
             patch("webhookshq.commands.events.WebHooksHQClient") as MockClient, \
             patch("webhookshq.commands.listen._resolve_project_id", return_value="proj-uuid"):

            mock_client = MockClient.return_value
            mock_client.get.return_value = self._sample_events()

            result = runner.invoke(app, ["events", "--project", "proj_test"])

        assert result.exit_code == 0
        assert "github" in result.output

    def test_events_no_results(self):
        with patch("webhookshq.commands.events._require_auth"), \
             patch("webhookshq.commands.events.WebHooksHQClient") as MockClient, \
             patch("webhookshq.commands.listen._resolve_project_id", return_value="proj-uuid"):

            mock_client = MockClient.return_value
            mock_client.get.return_value = {"data": [], "next_cursor": None}

            result = runner.invoke(app, ["events", "--project", "proj_test"])

        assert result.exit_code == 0
        assert "No events" in result.output


# ── Inspect command ────────────────────────────────────────────────────────────


class TestInspect:
    def test_inspect_event(self):
        event_id = "evt_" + "b" * 28
        with patch("webhookshq.commands.events._require_auth"), \
             patch("webhookshq.commands.events.WebHooksHQClient") as MockClient:

            mock_client = MockClient.return_value
            mock_client.get.return_value = {
                "id": event_id,
                "source": "stripe",
                "event_type": "charge.succeeded",
                "payload": {"amount": 1000},
                "received_at": "2025-01-01T12:00:00Z",
            }

            result = runner.invoke(app, ["inspect", event_id])

        assert result.exit_code == 0
        assert "stripe" in result.output


# ── Replay command ─────────────────────────────────────────────────────────────


class TestReplay:
    def test_replay_success(self):
        event_id = "a" * 32
        with patch("webhookshq.commands.replay._require_auth"), \
             patch("webhookshq.commands.replay.WebHooksHQClient") as MockClient:

            mock_client = MockClient.return_value
            mock_client.post.return_value = {
                "status": "success",
                "http_status": 200,
                "latency_ms": 42,
            }

            result = runner.invoke(app, ["replay", "event", event_id, "--url", "http://target.dev/hook"])

        assert result.exit_code == 0
        assert "Success" in result.output or "200" in result.output

    def test_replay_failure(self):
        event_id = "b" * 32
        with patch("webhookshq.commands.replay._require_auth"), \
             patch("webhookshq.commands.replay.WebHooksHQClient") as MockClient:

            mock_client = MockClient.return_value
            mock_client.post.return_value = {
                "status": "failed",
                "http_status": 500,
                "latency_ms": 100,
            }

            result = runner.invoke(app, ["replay", "event", event_id, "--url", "http://target.dev/hook"])

        assert result.exit_code != 0


# ── Timeline command ───────────────────────────────────────────────────────────


class TestTimeline:
    def test_timeline_session_created(self):
        stream_id = "stream_" + "c" * 20
        with patch("webhookshq.commands.replay._require_auth"), \
             patch("webhookshq.commands.replay.WebHooksHQClient") as MockClient:

            mock_client = MockClient.return_value
            mock_client.post.return_value = {
                "id": "session_" + "d" * 20,
                "total_events": 5,
                "status": "pending",
            }

            result = runner.invoke(
                app,
                ["timeline", stream_id, "--url", "http://target.dev/hook"],
            )

        assert result.exit_code == 0
        assert "5" in result.output or "events" in result.output.lower()


# ── Status command ────────────────────────────────────────────────────────────


class TestStatus:
    def test_status_pending(self):
        session_id = "s" * 36
        with patch("webhookshq.commands.replay._require_auth"), \
             patch("webhookshq.commands.replay.WebHooksHQClient") as MockClient:

            mock_client = MockClient.return_value
            mock_client.get.return_value = {
                "id": session_id,
                "status": "pending",
                "total_events": 10,
                "completed_events": 0,
                "completed_at": None,
            }

            result = runner.invoke(app, ["replay", "status", session_id])

        assert result.exit_code == 0
        assert "pending" in result.output.lower()
        assert "0" in result.output
        assert "10" in result.output

    def test_status_completed(self):
        session_id = "t" * 36
        with patch("webhookshq.commands.replay._require_auth"), \
             patch("webhookshq.commands.replay.WebHooksHQClient") as MockClient:

            mock_client = MockClient.return_value
            mock_client.get.return_value = {
                "id": session_id,
                "status": "completed",
                "total_events": 5,
                "completed_events": 5,
                "completed_at": "2026-05-26T10:00:00Z",
            }

            result = runner.invoke(app, ["replay", "status", session_id])

        assert result.exit_code == 0
        assert "completed" in result.output.lower()

    def test_status_not_found(self):
        session_id = "u" * 36
        with patch("webhookshq.commands.replay._require_auth"), \
             patch("webhookshq.commands.replay.WebHooksHQClient") as MockClient:

            mock_client = MockClient.return_value
            mock_client.get.side_effect = Exception("404 Not Found")

            result = runner.invoke(app, ["replay", "status", session_id])

        assert result.exit_code != 0


# ── Export command ─────────────────────────────────────────────────────────────


class TestExport:
    @pytest.mark.parametrize("fmt", ["curl", "python", "node", "postman"])
    def test_export_formats(self, fmt):
        event_id = "e" * 32
        code = {
            "curl": "curl -X POST https://example.com",
            "python": "import httpx",
            "node": "const axios = require",
            "postman": '{"info": {"name": "WebHooksHQ"}}',
        }[fmt]

        with patch("webhookshq.commands.export._require_auth"), \
             patch("webhookshq.commands.export.WebHooksHQClient") as MockClient:

            mock_client = MockClient.return_value
            mock_client.get.return_value = {"code": code}

            result = runner.invoke(app, ["export", event_id, "--format", fmt])

        assert result.exit_code == 0

    def test_export_invalid_format(self):
        event_id = "f" * 32
        with patch("webhookshq.commands.export._require_auth"), \
             patch("webhookshq.commands.export.WebHooksHQClient"):

            result = runner.invoke(app, ["export", event_id, "--format", "invalid"])

        assert result.exit_code != 0
        assert "Invalid format" in result.output or result.exit_code == 1
