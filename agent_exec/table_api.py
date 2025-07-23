from __future__ import annotations

from typing import Any, Protocol

import requests

from .errors import PermanentError, TransientError


class TableApi(Protocol):
    def create(self, table: str, record: dict[str, Any]) -> dict[str, Any]: ...
    def update(self, table: str, sys_id: str, fields: dict[str, Any]) -> dict[str, Any]: ...
    def find(self, table: str, query: str, fields: list[str], limit: int = 10) -> list[dict[str, Any]]: ...
