from __future__ import annotations

import time
from typing import Callable

from .audit import AuditLog
from .errors import PermanentError, TransientError
from .models import Action, Execution, Status
from .policy import Authorizer
from .table_api import TableApi

AGENT = "agent"


class AgentExecutor:
    """Runs one agent action through authorization, approval, retries and,
    when it cannot complete, escalation to a human operator."""

    def __init__(self, api: TableApi, actions: dict[str, Action], authorizer: Authorizer, audit: AuditLog,
                 max_attempts: int = 3, sleep: Callable[[float], None] = time.sleep) -> None:
        self._api, self._actions, self._authz, self._audit = api, actions, authorizer, audit
        self._max_attempts, self._sleep = max_attempts, sleep

    def submit(self, execution: Execution) -> Execution:
        action = self._actions.get(execution.action)
        if action is None:
            return self._deny(execution, "unknown action")
        decision = self._authz.can_request(execution.requested_by, action)
        if not decision.allowed:
            return self._deny(execution, decision.reason)
        self._audit.record(execution, "authorized", execution.requested_by)

        if action.restricted:
            # Never run a restricted action on the agent's own authority.
            execution.status = Status.AWAITING_APPROVAL
            self._audit.record(execution, "approval_requested", AGENT)
            return execution
        return self._run(execution, action)

    def approve(self, execution: Execution, approver: str) -> Execution:
        if execution.status is not Status.AWAITING_APPROVAL:
            raise ValueError("execution is not waiting for approval")
        decision = self._authz.can_approve(approver, execution)
        if not decision.allowed:
            # A bad approval attempt is logged but does not kill the request.
            self._audit.record(execution, "approval_refused", approver, decision.reason)
            return execution
        self._audit.record(execution, "approved", approver)
        return self._run(execution, self._actions[execution.action])

    def reject(self, execution: Execution, approver: str, reason: str) -> Execution:
        if execution.status is not Status.AWAITING_APPROVAL:
            raise ValueError("execution is not waiting for approval")
        decision = self._authz.can_approve(approver, execution)
        if not decision.allowed:
            self._audit.record(execution, "rejection_refused", approver, decision.reason)
            return execution
        self._audit.record(execution, "rejected", approver, reason)
        return self._deny(execution, f"rejected: {reason}")
