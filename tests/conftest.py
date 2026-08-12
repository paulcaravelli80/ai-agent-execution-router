from __future__ import annotations

from typing import Any

import pytest

from agent_exec.actions import REQUIRED_PARAMS, ROUTES, default_actions
from agent_exec.audit import AuditLog
from agent_exec.executor import AgentExecutor
from agent_exec.policy import Authorizer
from agent_exec.router import TaskRouter
from agent_exec.store import ExecutionStore

ROLES = {"dana": {"itil"}, "omar": {"itil", "approver"}, "lee": {"approver"}, "guest": set()}


class FakeTableApi:
    """Records calls. `update_failures` and `create_failures` are raised in order."""

    def __init__(self) -> None:
        self.update_failures: list[Exception] = []
        self.create_failures: list[Exception] = []
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    def create(self, table: str, record: dict[str, Any]) -> dict[str, Any]:
        if self.create_failures:
            raise self.create_failures.pop(0)
        self.calls.append(("create", table, record))
        return {"sys_id": f"{table}-{len(self.calls)}"}

    def update(self, table: str, sys_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        if self.update_failures:
            raise self.update_failures.pop(0)
        self.calls.append(("update", table, fields))
        return {"sys_id": sys_id, **fields}

    def find(self, table: str, query: str, fields: list[str], limit: int = 10) -> list[dict[str, Any]]:
        return []


class Clock:
    def __init__(self) -> None:
        self.now = 1_000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def api() -> FakeTableApi:
    return FakeTableApi()


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def audit(clock: Clock) -> AuditLog:
    return AuditLog(clock=clock)


@pytest.fixture
def executor(api: FakeTableApi, audit: AuditLog) -> AgentExecutor:
    authorizer = Authorizer(lambda user: ROLES.get(user, set()))
    return AgentExecutor(api, default_actions(), authorizer, audit, sleep=lambda _: None)


@pytest.fixture
def store() -> ExecutionStore:
    return ExecutionStore()


@pytest.fixture
def router() -> TaskRouter:
    return TaskRouter(ROUTES, REQUIRED_PARAMS)
