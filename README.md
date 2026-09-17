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
