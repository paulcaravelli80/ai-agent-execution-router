import pytest
import requests

from agent_exec.errors import PermanentError, TransientError
from agent_exec.table_api import ServiceNowTableClient


class FakeResponse:
    def __init__(self, status_code, payload=None, text=""):
        self.status_code, self._payload, self.text = status_code, payload, text

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, outcome):
        self.headers, self.outcome, self.requests = {}, outcome, []

    def request(self, method, url, **kwargs):
        self.requests.append((method, url, kwargs))
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


def client(outcome):
    session = FakeSession(outcome)
    return ServiceNowTableClient("dev12345", "tok", session=session), session


def test_update_patches_the_record_and_unwraps_result():
    c, session = client(FakeResponse(200, {"result": {"sys_id": "abc", "state": "7"}}))
    assert c.update("incident", "abc", {"state": "7"}) == {"sys_id": "abc", "state": "7"}
    method, url, kwargs = session.requests[0]
    assert (method, url) == ("PATCH", "https://dev12345.service-now.com/api/now/table/incident/abc")
    assert kwargs["json"] == {"state": "7"} and kwargs["timeout"] == 10.0
    assert session.headers["Authorization"] == "Bearer tok"


def test_find_sends_sysparm_query_fields_and_limit():
    c, session = client(FakeResponse(200, {"result": [{"number": "INC001"}]}))
    rows = c.find("incident", "active=true^priority=1", ["number", "state"], limit=5)
    assert rows == [{"number": "INC001"}]
    assert session.requests[0][2]["params"] == {
        "sysparm_query": "active=true^priority=1", "sysparm_fields": "number,state", "sysparm_limit": 5,
    }
