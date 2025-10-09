"""The actions an agent may run. Each handler is one REST call."""
from __future__ import annotations

from typing import Any

from .models import Action
from .table_api import TableApi

INCIDENT_CLOSED = "7"  # out-of-box incident state value for Closed


def add_comment(api: TableApi, p: dict[str, Any]) -> dict[str, Any]:
    return api.update("incident", p["sys_id"], {"comments": p["text"]})
