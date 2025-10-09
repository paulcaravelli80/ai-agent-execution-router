from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable

from .models import Execution


@dataclass(frozen=True)
class AuditEvent:
    execution_id: str
    event: str
    actor: str
    detail: str
    at: float


class AuditLog:
    """Append-only. Every state change and authorization decision lands here.

    `sink` receives each event as it is written, for example to forward it to
    a ServiceNow table or a log pipeline. A failing sink never blocks the
    execution; the in-memory copy stays authoritative for this process.
    """

    def __init__(self, sink: Callable[[AuditEvent], None] | None = None,
                 clock: Callable[[], float] = time.time) -> None:
        self._events: list[AuditEvent] = []
        self._sink = sink
        self._clock = clock
        self.sink_failures = 0
