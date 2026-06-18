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
