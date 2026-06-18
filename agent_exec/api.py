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

    @app.get("/executions/{execution_id}")
    def get(execution_id: str) -> dict[str, Any]:
        return load(execution_id).to_dict()

    @app.get("/executions/{execution_id}/audit")
    def audit_trail(execution_id: str) -> list[dict[str, Any]]:
        load(execution_id)
        return [vars(e) for e in audit.events(execution_id)]

    @app.post("/executions/{execution_id}/approve")
    def approve(execution_id: str, x_user: str = Header()) -> dict[str, Any]:
        execution = load(execution_id)
        if execution.status is not Status.AWAITING_APPROVAL:
            raise HTTPException(409, f"execution is {execution.status.value}")
        executor.approve(execution, x_user)
        if execution.status is Status.AWAITING_APPROVAL:
            raise HTTPException(403, "not allowed to approve this execution")
        return execution.to_dict()

    @app.post("/executions/{execution_id}/reject")
    def reject(execution_id: str, body: RejectRequest, x_user: str = Header()) -> dict[str, Any]:
        execution = load(execution_id)
        if execution.status is not Status.AWAITING_APPROVAL:
            raise HTTPException(409, f"execution is {execution.status.value}")
        executor.reject(execution, x_user, body.reason)
        if execution.status is Status.AWAITING_APPROVAL:
            raise HTTPException(403, "not allowed to reject this execution")
        return execution.to_dict()

    return app
