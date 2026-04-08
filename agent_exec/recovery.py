from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable

from .executor import AgentExecutor
from .models import Status
from .store import ExecutionStore


@dataclass(frozen=True)
class SweepResult:
    approvals_expired: int
    escalations_retried: int
    escalations_still_pending: int


class Sweeper:
    """Periodic job for the two states that would otherwise wait forever:
    approvals nobody answered, and escalations whose task could not be created."""

    def __init__(self, executor: AgentExecutor, store: ExecutionStore, approval_ttl_s: float = 4 * 3600,
                 clock: Callable[[], float] = time.time) -> None:
        self._executor, self._store, self._ttl, self._clock = executor, store, approval_ttl_s, clock

    def run_once(self) -> SweepResult:
        now = self._clock()
        expired = [e for e in self._store.by_status(Status.AWAITING_APPROVAL) if now - e.updated_at > self._ttl]
        for execution in expired:
            self._executor.escalate(execution, "approval timed out")

        retried = pending = 0
        for execution in self._store.by_status(Status.ESCALATED):
            if execution in expired or execution.escalation_ref is not None:
                continue
            retried += 1
            if self._executor.retry_escalation(execution).escalation_ref is None:
                pending += 1
        return SweepResult(len(expired), retried, pending)
