import pytest
from fastapi.testclient import TestClient

from agent_exec.api import create_app


@pytest.fixture
def http(executor, store, router, audit):
    return TestClient(create_app(executor, store, router, audit))


def submit(http, user, intent, params, confidence=0.95, key=None):
    body = {"intent": intent, "confidence": confidence, "params": params, "idempotency_key": key}
    return http.post("/executions", json=body, headers={"X-User": user})
