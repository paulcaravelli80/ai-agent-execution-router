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
