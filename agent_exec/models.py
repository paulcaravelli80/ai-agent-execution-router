from __future__ import annotations

import time
import uuid
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Callable

UNROUTED = "(unrouted)"


class Status(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    AWAITING_APPROVAL = "awaiting_approval"
    SUCCEEDED = "succeeded"
    DENIED = "denied"
    ESCALATED = "escalated"


@dataclass(frozen=True)
class Action:
    name: str                 # "incident.close"
    required_role: str        # role the requesting user must hold
    dependency: str           # downstream system, used when grouping failures
    handler: Callable[[Any, dict[str, Any]], dict[str, Any]]
    restricted: bool = False  # restricted actions need a human approval


@dataclass
class Execution:
    action: str
    requested_by: str
    params: dict[str, Any]
    idempotency_key: str | None = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    status: Status = Status.QUEUED
    attempts: int = 0
    result: dict[str, Any] | None = None
    error: str | None = None
    escalation_ref: str | None = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        return data
