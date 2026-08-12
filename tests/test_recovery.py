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
