import pytest
import requests

from agent_exec.errors import PermanentError, TransientError
from agent_exec.table_api import ServiceNowTableClient


class FakeResponse:
    def __init__(self, status_code, payload=None, text=""):
        self.status_code, self._payload, self.text = status_code, payload, text

    def json(self):
        return self._payload
