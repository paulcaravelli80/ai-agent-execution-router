"""HTTP layer. Identity comes from the X-User header, which the API gateway
sets after it has authenticated the caller; this service never trusts a user
name from the request body."""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Header, HTTPException, Response
from pydantic import BaseModel, Field

from .audit import AuditLog
from .executor import AgentExecutor
from .models import UNROUTED, Execution, Status
from .router import Intent, TaskRouter
from .store import ExecutionStore


class SubmitRequest(BaseModel):
    intent: str
    confidence: float = Field(ge=0, le=1)
    params: dict[str, Any] = {}
    idempotency_key: str | None = None


class RejectRequest(BaseModel):
    reason: str = Field(min_length=3)


def create_app(executor: AgentExecutor, store: ExecutionStore, router: TaskRouter, audit: AuditLog) -> FastAPI:
    app = FastAPI(title="agent-exec")

    def load(execution_id: str) -> Execution:
        execution = store.get(execution_id)
        if execution is None:
            raise HTTPException(404, "execution not found")
        return execution

    @app.post("/executions", status_code=201)
    def submit(body: SubmitRequest, response: Response, x_user: str = Header()) -> dict[str, Any]:
        route = router.route(Intent(body.intent, body.confidence, body.params))
        candidate = Execution(route.action or UNROUTED, x_user, body.params, body.idempotency_key)
        execution, created = store.add(candidate)
        if not created:
            response.status_code = 200  # replay of an earlier request
            return execution.to_dict()
        if route.action is None:
            executor.escalate(execution, f"routing: {route.reason}")
        else:
            executor.submit(execution)
        return execution.to_dict()
