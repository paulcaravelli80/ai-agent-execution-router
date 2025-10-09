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
