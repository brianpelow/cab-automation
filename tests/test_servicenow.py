"""The ServiceNow client fails closed."""

from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient

from cab.api import gate
from cab.core.config import CABConfig
from cab.models.change import ChangeRequest
from cab.servicenow.client import ServiceNowClient, ServiceNowError, _map_approval

LIVE = CABConfig(servicenow_url="https://snow.example.com", servicenow_token="t")


def live(handler) -> ServiceNowClient:
    return ServiceNowClient(LIVE, transport=httpx.MockTransport(handler))


def rows(*items: dict):
    return lambda request: httpx.Response(200, json={"result": list(items)})


def test_sample_submit_is_labelled() -> None:
    ticket = ServiceNowClient(CABConfig()).submit_change(ChangeRequest(service_name="svc"))
    assert ticket.startswith("SAMPLE-")


def test_sample_status_is_unverified() -> None:
    assert ServiceNowClient(CABConfig()).get_approval_status("CHG0012345").status == "unverified"


def test_approved_ticket_is_read_from_the_approval_column() -> None:
    client = live(rows({"number": "CHG1", "approval": "approved", "state": "-2"}))
    assert client.get_approval_status("CHG1").status == "approved"


def test_unknown_ticket_raises() -> None:
    with pytest.raises(ServiceNowError):
        live(rows()).get_approval_status("CHG404")


def test_a_different_ticket_in_the_response_raises() -> None:
    with pytest.raises(ServiceNowError):
        live(rows({"number": "CHG2", "approval": "approved"})).get_approval_status("CHG1")


@pytest.mark.parametrize("code", [401, 404, 500])
def test_http_failure_raises(code: int) -> None:
    client = live(lambda request: httpx.Response(code))
    with pytest.raises(ServiceNowError):
        client.get_approval_status("CHG1")
    with pytest.raises(ServiceNowError):
        client.submit_change(ChangeRequest(service_name="svc"))


@pytest.mark.parametrize(
    ("approval", "state", "expected"),
    [
        ("approved", "-2", "approved"),
        ("requested", "-3", "pending"),
        ("not requested", "1", "pending"),
        ("", "0", "pending"),
        ("rejected", "-5", "rejected"),
        ("approved", "3", "closed"),
        ("approved", "4", "closed"),
    ],
)
def test_approval_mapping(approval: str, state: str, expected: str) -> None:
    assert _map_approval(approval, state) == expected


def test_gate_returns_502_when_servicenow_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(self, ticket: str) -> None:
        raise ServiceNowError("down")

    monkeypatch.setattr(ServiceNowClient, "get_approval_status", broken)
    body = {"service_name": "s", "environment": "prod", "snow_ticket": "CHG1"}
    assert TestClient(gate.app).post("/gate/check", json=body).status_code == 502
