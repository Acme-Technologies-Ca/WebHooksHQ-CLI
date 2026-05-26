from __future__ import annotations

from typing import Any

import httpx

from webhookshq import config


class WebHooksHQClient:
    """Thin httpx wrapper around the WebHooksHQ REST API."""

    def __init__(self) -> None:
        self.base_url = config.get_api_url()
        self.token = config.get_token()

    def _headers(self) -> dict[str, str]:
        if self.token:
            return {"Authorization": f"Bearer {self.token}"}
        return {}

    def get(self, path: str, **params: Any) -> Any:
        with httpx.Client(base_url=self.base_url, timeout=30) as client:
            resp = client.get(f"/api/v1{path}", params={k: v for k, v in params.items() if v is not None}, headers=self._headers())
            resp.raise_for_status()
            return resp.json()

    def post(self, path: str, body: dict | None = None) -> Any:
        with httpx.Client(base_url=self.base_url, timeout=30) as client:
            resp = client.post(f"/api/v1{path}", json=body, headers=self._headers())
            resp.raise_for_status()
            return resp.json()

    def stream_events(self, project_id: str):
        """Yield SSE event dicts as they arrive."""
        import json as _json
        url = f"{self.base_url}/api/v1/events/stream"
        headers = self._headers()
        with httpx.Client(timeout=None) as client:
            with client.stream(
                "GET",
                url,
                params={"project_id": project_id, "token": self.token},
                headers=headers,
            ) as resp:
                resp.raise_for_status()
                for line in resp.iter_lines():
                    if line.startswith("data: "):
                        try:
                            yield _json.loads(line[6:])
                        except Exception:
                            pass

    def request_otp(self, email: str) -> None:
        with httpx.Client(base_url=self.base_url, timeout=30) as client:
            resp = client.post("/api/v1/auth/request-otp", json={"email": email})
            resp.raise_for_status()

    def verify_otp(self, email: str, code: str) -> str:
        """Returns short-lived JWT access_token."""
        with httpx.Client(base_url=self.base_url, timeout=30) as client:
            resp = client.post("/api/v1/auth/verify-otp", json={"email": email, "code": code})
            resp.raise_for_status()
            return resp.json()["access_token"]

    def create_api_key(self, name: str, jwt_token: str) -> str:
        """Returns the plaintext api_key (shown once). Requires a short-lived JWT."""
        with httpx.Client(base_url=self.base_url, timeout=30) as client:
            resp = client.post(
                "/api/v1/auth/api-keys",
                json={"name": name},
                headers={"Authorization": f"Bearer {jwt_token}"},
            )
            resp.raise_for_status()
            return resp.json()["api_key"]
