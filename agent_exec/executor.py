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

    def escalate(self, execution: Execution, reason: str) -> Execution:
        """Recovery path: hand the work to a human with the full context."""
        execution.status, execution.error = Status.ESCALATED, reason
        self._audit.record(execution, "escalated", AGENT, reason)
        return self.retry_escalation(execution)

    def retry_escalation(self, execution: Execution) -> Execution:
        if execution.escalation_ref is not None:
            return execution
        try:
            task = self._api.create(
                "task",
                {
                    "short_description": f"Agent action needs a human: {execution.action}",
                    "description": f"execution={execution.id} requested_by={execution.requested_by} "
                    f"attempts={execution.attempts} reason={execution.error}",
                    "assignment_group": "agent_operations",
                },
            )
            execution.escalation_ref = task["sys_id"]
            self._audit.record(execution, "escalation_task_created", AGENT, execution.escalation_ref)
        except (TransientError, PermanentError) as exc:
            # The escalation target is down too. Keep the state; the sweeper retries.
            self._audit.record(execution, "escalation_failed", AGENT, str(exc))
        return execution

    # -- internals ---------------------------------------------------------
    def _run(self, execution: Execution, action: Action) -> Execution:
        execution.status = Status.RUNNING
        while execution.attempts < self._max_attempts:
            execution.attempts += 1
            try:
                execution.result = action.handler(self._api, execution.params)
                execution.status, execution.error = Status.SUCCEEDED, None
                self._audit.record(execution, "succeeded", AGENT)
                return execution
            except TransientError as exc:
                execution.error = f"transient: {exc}"
                self._audit.record(execution, "retry", AGENT, execution.error)
                if execution.attempts < self._max_attempts:
                    self._sleep(min(2 ** execution.attempts, 30))
            except PermanentError as exc:
                execution.error = f"permanent: {exc}"
                break
        return self.escalate(execution, execution.error or "failed")

    def _deny(self, execution: Execution, reason: str) -> Execution:
        execution.status, execution.error = Status.DENIED, reason
        self._audit.record(execution, "denied", execution.requested_by, reason)
        return execution
