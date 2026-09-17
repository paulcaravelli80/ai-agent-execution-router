# 01 - Agent execution service

## Purpose

An AI agent decides it wants to do something to a record, for example close an
incident. This service is the layer between that decision and the system of
record. It decides whether the action may run, who has to approve it, what
happens when the downstream API fails, and it keeps a record of every step.

## Resume bullets covered

| Bullet | Where |
|---|---|
| Backend services for agent execution and task routing, integrated through REST APIs | `router.py`, `executor.py`, `api.py`, `table_api.py` |
| Authorization checks, execution tracking and audit logging for restricted actions | `policy.py`, `store.py`, `audit.py` |
| Automated tests for execution failures, restricted actions and escalation | `tests/` |
| Failure recovery and human approval paths | `executor.py` (retry, escalate), `recovery.py` (sweeper) |
| Troubleshooting integration failures from execution records and dependencies | `diagnostics.py` |

## Layout

```
agent_exec/
  api.py          HTTP endpoints (FastAPI): submit, get, approve, reject, audit trail
  router.py       maps an agent intent to an action, or to a human
  executor.py     authorization -> approval -> run with retries -> escalation
  policy.py       who may request, who may approve (separation of duties)
  actions.py      the allowed actions and their REST handlers
  table_api.py    client for the ServiceNow Table API, classifies errors
  audit.py        append-only audit log with an optional external sink
  store.py        execution records with idempotency keys
  recovery.py     sweeper for expired approvals and failed escalations
  diagnostics.py  groups failures by downstream dependency
tests/            34 tests, no network
```

## Design notes

- A restricted action never runs on the agent's own authority. It waits for a
  human with the approver role, and the requester cannot approve their own
  request.
- Errors are split into transient (429, 5xx, network) and permanent (other
  4xx). Transient errors are retried with backoff; permanent ones are not.
- An action that cannot complete becomes a task for a human, carrying the
  execution id and the error. If creating that task also fails, the sweeper
  retries it, so nothing is dropped silently.
- A repeated idempotency key returns the first execution, so a client retry
  cannot run the same action twice.
- A low-confidence or incomplete agent intent is routed to a human before any
  API call is made.

## Limits

- The store and audit log are in memory. A deployment would back them with tables.
- Identity comes from an `X-User` header that an API gateway is assumed to set.
- The Table API client is tested with a fake HTTP session, not a live instance.
