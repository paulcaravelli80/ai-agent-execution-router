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

    def find(self, table: str, query: str, fields: list[str], limit: int = 10) -> list[dict[str, Any]]:
        params = {"sysparm_query": query, "sysparm_fields": ",".join(fields), "sysparm_limit": limit}
        return self._send("GET", f"{self._base}/{table}", params=params)

    def _send(self, method: str, url: str, **kwargs: Any) -> Any:
        try:
            resp = self._session.request(method, url, timeout=self._timeout, **kwargs)
        except requests.RequestException as exc:
            raise TransientError(f"{method} {url}: {exc}") from exc
        if resp.status_code == 429 or resp.status_code >= 500:
            raise TransientError(f"{method} {url} -> {resp.status_code}")
        if resp.status_code >= 400:
            raise PermanentError(f"{method} {url} -> {resp.status_code}: {resp.text[:200]}")
        return resp.json()["result"]
