from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .models import Action, Execution

APPROVER_ROLE = "approver"


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str = ""
