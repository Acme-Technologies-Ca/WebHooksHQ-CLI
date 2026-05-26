from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

CONFIG_DIR = Path.home() / ".webhookshq"
CONFIG_FILE = CONFIG_DIR / "config.json"


def _load() -> dict[str, Any]:
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text())
        except Exception:
            return {}
    return {}


def _save(data: dict[str, Any]) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(data, indent=2))
    CONFIG_FILE.chmod(0o600)  # user-only read


def get(key: str, default: Any = None) -> Any:
    return _load().get(key, default)


def set_value(key: str, value: Any) -> None:
    data = _load()
    data[key] = value
    _save(data)


def delete(key: str) -> None:
    data = _load()
    data.pop(key, None)
    _save(data)


def get_api_url() -> str:
    return get("api_url", "http://localhost:8000")


def get_token() -> str | None:
    return get("api_key") or get("access_token")


def is_authenticated() -> bool:
    return get_token() is not None
