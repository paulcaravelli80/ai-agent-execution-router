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


def failure_summary(executions: list[Execution], actions: dict[str, Action]) -> list[FailureGroup]:
    """Groups escalated executions by downstream dependency and failure kind.
    Many transient failures on one dependency means that system is degraded;
    permanent failures usually mean a contract or permission change."""
    counts: Counter[tuple[str, str]] = Counter()
    samples: dict[tuple[str, str], str] = {}
    for ex in executions:
        if ex.status is not Status.ESCALATED or not ex.error:
            continue
        action = actions.get(ex.action)
        dependency = action.dependency if action else "router"
        kind = ex.error.split(":", 1)[0] if ex.error.startswith(("transient", "permanent")) else "other"
        counts[(dependency, kind)] += 1
        samples.setdefault((dependency, kind), ex.error)
    return [FailureGroup(d, k, n, samples[(d, k)]) for (d, k), n in counts.most_common()]
