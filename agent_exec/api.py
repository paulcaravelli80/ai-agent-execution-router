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
