from __future__ import annotations

from typing import Any, Protocol

import requests

from .errors import PermanentError, TransientError


class TableApi(Protocol):
    def create(self, table: str, record: dict[str, Any]) -> dict[str, Any]: ...
    def update(self, table: str, sys_id: str, fields: dict[str, Any]) -> dict[str, Any]: ...
    def find(self, table: str, query: str, fields: list[str], limit: int = 10) -> list[dict[str, Any]]: ...


class ServiceNowTableClient:
    """Thin client over the ServiceNow Table API (/api/now/table/{table})."""

    def __init__(self, instance: str, token: str, timeout: float = 10.0,
                 session: requests.Session | None = None) -> None:
        self._base = f"https://{instance}.service-now.com/api/now/table"
        self._timeout = timeout
        self._session = session or requests.Session()
        self._session.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/json"})

    def create(self, table: str, record: dict[str, Any]) -> dict[str, Any]:
        return self._send("POST", f"{self._base}/{table}", json=record)

    def update(self, table: str, sys_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        return self._send("PATCH", f"{self._base}/{table}/{sys_id}", json=fields)
