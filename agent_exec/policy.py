from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .models import Action, Execution

APPROVER_ROLE = "approver"


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str = ""


class Authorizer:
    """Authorization is decided here and nowhere else, so it can be tested alone."""

    def __init__(self, roles_of: Callable[[str], set[str]]) -> None:
        self._roles_of = roles_of

    def can_request(self, user: str, action: Action) -> Decision:
        if action.required_role not in self._roles_of(user):
            return Decision(False, f"missing role {action.required_role}")
        return Decision(True)

    def can_approve(self, approver: str, execution: Execution) -> Decision:
        # Separation of duties: nobody approves their own restricted action.
        if approver == execution.requested_by:
            return Decision(False, "requester cannot approve own action")
        if APPROVER_ROLE not in self._roles_of(approver):
            return Decision(False, "approver lacks approver role")
        return Decision(True)
