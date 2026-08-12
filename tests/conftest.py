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
