"""Troubleshooting helpers: read execution records, point at the dependency."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from .models import Action, Execution, Status


@dataclass(frozen=True)
class FailureGroup:
    dependency: str
    kind: str        # "transient" or "permanent" or "other"
    count: int
    sample_error: str
