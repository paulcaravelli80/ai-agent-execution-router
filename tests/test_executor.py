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
