from __future__ import annotations

from .models import Execution, Status


class ExecutionStore:
    """In-memory execution records. A real deployment backs this with a table;
    the interface is what the rest of the service depends on."""

    def __init__(self) -> None:
        self._by_id: dict[str, Execution] = {}
        self._by_key: dict[str, str] = {}

    def add(self, execution: Execution) -> tuple[Execution, bool]:
        """Returns (record, created). A repeated idempotency key returns the
        first record, so a client retry never runs the action twice."""
        key = execution.idempotency_key
        if key is not None and key in self._by_key:
            return self._by_id[self._by_key[key]], False
        self._by_id[execution.id] = execution
        if key is not None:
            self._by_key[key] = execution.id
        return execution, True
