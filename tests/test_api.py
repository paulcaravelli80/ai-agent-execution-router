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


def test_missing_identity_header_is_rejected(http):
    assert http.post("/executions", json={"intent": "x", "confidence": 1}).status_code == 422


def test_unroutable_intent_is_escalated_to_a_human(http, api):
    res = submit(http, "dana", "close_incident", CLOSE, confidence=0.3)
    body = res.json()
    assert body["status"] == "escalated" and body["error"].startswith("routing: confidence")
    assert api.calls[0][:2] == ("create", "task")


def test_restricted_action_approval_flow_over_http(http, api):
    created = submit(http, "dana", "close_incident", CLOSE).json()
    assert created["status"] == "awaiting_approval" and api.calls == []
    url = f"/executions/{created['id']}"

    assert http.post(f"{url}/approve", headers={"X-User": "dana"}).status_code == 403  # own request
    assert http.post(f"{url}/approve", headers={"X-User": "guest"}).status_code == 403  # no role
    assert api.calls == []

    approved = http.post(f"{url}/approve", headers={"X-User": "lee"})
    assert approved.status_code == 200 and approved.json()["status"] == "succeeded"
    assert http.post(f"{url}/approve", headers={"X-User": "lee"}).status_code == 409  # already done

    trail = [e["event"] for e in http.get(f"{url}/audit").json()]
    assert trail == ["authorized", "approval_requested", "approval_refused", "approval_refused", "approved", "succeeded"]


def test_reject_requires_a_reason(http):
    created = submit(http, "dana", "close_incident", CLOSE).json()
    url = f"/executions/{created['id']}/reject"
    assert http.post(url, json={"reason": ""}, headers={"X-User": "lee"}).status_code == 422
    assert http.post(url, json={"reason": "no thanks"}, headers={"X-User": "guest"}).status_code == 403
    res = http.post(url, json={"reason": "not confirmed by customer"}, headers={"X-User": "lee"})
    assert res.json()["status"] == "denied"


def test_unknown_execution_is_404(http):
    assert http.get("/executions/nope").status_code == 404
