import pytest
from fastapi.testclient import TestClient

from agent_exec.api import create_app


@pytest.fixture
def http(executor, store, router, audit):
    return TestClient(create_app(executor, store, router, audit))


def submit(http, user, intent, params, confidence=0.95, key=None):
    body = {"intent": intent, "confidence": confidence, "params": params, "idempotency_key": key}
    return http.post("/executions", json=body, headers={"X-User": user})


COMMENT = {"sys_id": "inc1", "text": "hi"}
CLOSE = {"sys_id": "inc1", "close_code": "Solved", "close_notes": "done"}


def test_submit_runs_an_unrestricted_action(http, api):
    res = submit(http, "dana", "comment_on_incident", COMMENT)
    assert res.status_code == 201 and res.json()["status"] == "succeeded"
    assert len(api.calls) == 1


def test_replayed_idempotency_key_does_not_run_the_action_twice(http, api):
    first = submit(http, "dana", "comment_on_incident", COMMENT, key="k-1")
    second = submit(http, "dana", "comment_on_incident", COMMENT, key="k-1")
    assert (first.status_code, second.status_code) == (201, 200)
    assert first.json()["id"] == second.json()["id"] and len(api.calls) == 1
