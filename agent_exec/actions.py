"""The actions an agent may run. Each handler is one REST call."""
from __future__ import annotations

from typing import Any

from .models import Action
from .table_api import TableApi

INCIDENT_CLOSED = "7"  # out-of-box incident state value for Closed


def add_comment(api: TableApi, p: dict[str, Any]) -> dict[str, Any]:
    return api.update("incident", p["sys_id"], {"comments": p["text"]})


def assign_group(api: TableApi, p: dict[str, Any]) -> dict[str, Any]:
    return api.update("incident", p["sys_id"], {"assignment_group": p["group"]})


def close_incident(api: TableApi, p: dict[str, Any]) -> dict[str, Any]:
    return api.update(
        "incident",
        p["sys_id"],
        {"state": INCIDENT_CLOSED, "close_code": p["close_code"], "close_notes": p["close_notes"]},
    )


def default_actions() -> dict[str, Action]:
    table = "servicenow.table.incident"
    actions = [
        Action("incident.add_comment", "itil", table, add_comment),
        Action("incident.assign_group", "itil", table, assign_group),
        Action("incident.close", "itil", table, close_incident, restricted=True),
    ]
    return {a.name: a for a in actions}


ROUTES = {
    "comment_on_incident": "incident.add_comment",
    "reassign_incident": "incident.assign_group",
    "close_incident": "incident.close",
}

REQUIRED_PARAMS = {
    "incident.add_comment": ("sys_id", "text"),
    "incident.assign_group": ("sys_id", "group"),
    "incident.close": ("sys_id", "close_code", "close_notes"),
}
