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
