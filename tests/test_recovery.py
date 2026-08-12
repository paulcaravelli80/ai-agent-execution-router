from agent_exec.diagnostics import failure_summary
from agent_exec.actions import default_actions
from agent_exec.errors import PermanentError, TransientError
from agent_exec.models import Execution, Status
from agent_exec.recovery import Sweeper

COMMENT = {"sys_id": "inc1", "text": "hi"}
CLOSE = {"sys_id": "inc1", "close_code": "Solved", "close_notes": "done"}


def test_unanswered_approval_is_escalated_after_the_ttl(executor, store, api, clock):
    ex, _ = store.add(Execution("incident.close", "dana", CLOSE))
    executor.submit(ex)
    sweeper = Sweeper(executor, store, approval_ttl_s=600, clock=clock)

    clock.now += 599
    assert sweeper.run_once().approvals_expired == 0 and ex.status is Status.AWAITING_APPROVAL

    clock.now += 2
    assert sweeper.run_once().approvals_expired == 1
    assert ex.status is Status.ESCALATED and ex.error == "approval timed out" and ex.escalation_ref


def test_escalation_is_retried_when_the_task_table_was_down(executor, store, api, clock):
    api.update_failures = [PermanentError("403")]
    api.create_failures = [TransientError("503")]
    ex, _ = store.add(Execution("incident.add_comment", "dana", COMMENT))
    executor.submit(ex)
    assert ex.status is Status.ESCALATED and ex.escalation_ref is None  # nobody was told yet

    result = Sweeper(executor, store, clock=clock).run_once()
    assert (result.escalations_retried, result.escalations_still_pending) == (1, 0)
    assert ex.escalation_ref is not None


def test_failure_summary_points_at_the_failing_dependency(executor, store, api):
    api.update_failures = [TransientError("503")] * 6 + [PermanentError("403 ACL")]
    for _ in range(3):
        ex, _ = store.add(Execution("incident.add_comment", "dana", COMMENT))
        executor.submit(ex)
    groups = failure_summary(store.all(), default_actions())
    assert [(g.dependency, g.kind, g.count) for g in groups] == [
        ("servicenow.table.incident", "transient", 2),
        ("servicenow.table.incident", "permanent", 1),
    ]
