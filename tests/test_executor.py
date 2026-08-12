from agent_exec.errors import PermanentError, TransientError
from agent_exec.models import Execution, Status

COMMENT = {"sys_id": "inc1", "text": "restarted the service"}
CLOSE = {"sys_id": "inc1", "close_code": "Solved", "close_notes": "restarted"}


def test_unauthorized_user_is_denied_and_nothing_is_called(executor, api, audit):
    ex = executor.submit(Execution("incident.add_comment", "guest", COMMENT))
    assert ex.status is Status.DENIED and api.calls == []
    assert audit.names(ex.id) == ["denied"]


def test_unknown_action_is_denied(executor, api):
    ex = executor.submit(Execution("incident.delete", "dana", {}))
    assert ex.status is Status.DENIED and ex.error == "unknown action"


def test_transient_failure_is_retried_then_succeeds(executor, api, audit):
    api.update_failures = [TransientError("503"), TransientError("503")]
    ex = executor.submit(Execution("incident.add_comment", "dana", COMMENT))
    assert ex.status is Status.SUCCEEDED and ex.attempts == 3 and ex.error is None
    assert audit.names(ex.id) == ["authorized", "retry", "retry", "succeeded"]


def test_exhausted_retries_escalate_to_a_human_task(executor, api):
    api.update_failures = [TransientError("503")] * 3
    ex = executor.submit(Execution("incident.add_comment", "dana", COMMENT))
    assert ex.status is Status.ESCALATED and ex.escalation_ref is not None
    kind, table, record = api.calls[-1]
    assert (kind, table) == ("create", "task") and ex.id in record["description"]


def test_permanent_failure_escalates_without_retrying(executor, api):
    api.update_failures = [PermanentError("403 ACL")]
    ex = executor.submit(Execution("incident.add_comment", "dana", COMMENT))
    assert ex.status is Status.ESCALATED and ex.attempts == 1
    assert ex.error.startswith("permanent")


def test_restricted_action_waits_for_approval_and_runs_after_it(executor, api, audit):
    ex = executor.submit(Execution("incident.close", "dana", CLOSE))
    assert ex.status is Status.AWAITING_APPROVAL and api.calls == []
    executor.approve(ex, "omar")
    assert ex.status is Status.SUCCEEDED and api.calls[0][2]["state"] == "7"
    assert audit.names(ex.id) == ["authorized", "approval_requested", "approved", "succeeded"]


def test_requester_cannot_approve_own_restricted_action(executor, api, audit):
    ex = executor.submit(Execution("incident.close", "omar", CLOSE))
    executor.approve(ex, "omar")
    assert ex.status is Status.AWAITING_APPROVAL and api.calls == []
    assert audit.names(ex.id)[-1] == "approval_refused"


def test_user_without_approver_role_cannot_approve(executor, api):
    ex = executor.submit(Execution("incident.close", "omar", CLOSE))
    executor.approve(ex, "dana")
    assert ex.status is Status.AWAITING_APPROVAL and api.calls == []


def test_rejection_denies_and_keeps_the_reason(executor, api, audit):
    ex = executor.submit(Execution("incident.close", "dana", CLOSE))
    executor.reject(ex, "omar", "customer has not confirmed")
    assert ex.status is Status.DENIED and "customer has not confirmed" in ex.error
    assert api.calls == []


def test_failing_audit_sink_does_not_block_execution(api):
    from agent_exec.actions import default_actions
    from agent_exec.audit import AuditLog
    from agent_exec.executor import AgentExecutor
    from agent_exec.policy import Authorizer

    def broken_sink(_event):
        raise RuntimeError("log pipeline down")

    audit = AuditLog(sink=broken_sink)
    executor = AgentExecutor(api, default_actions(), Authorizer(lambda _: {"itil"}), audit)
    ex = executor.submit(Execution("incident.add_comment", "dana", COMMENT))
    assert ex.status is Status.SUCCEEDED and audit.sink_failures == 2
