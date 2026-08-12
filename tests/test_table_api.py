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
