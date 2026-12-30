"""ServiceNow change client. Fails closed: an unread approval is never an approval."""

from __future__ import annotations

import uuid
from typing import Any

import httpx

from cab.core.config import CABConfig
from cab.models.change import ApprovalStatus, ChangeRequest


class ServiceNowError(RuntimeError):
    """ServiceNow is configured but could not be read or written."""


class ServiceNowClient:
    """Client for the ServiceNow change_request table.

    Without a token the client runs in sample mode. Sample submissions get a
    SAMPLE- ticket number, and a sample ticket is always "unverified", so sample
    mode cannot open the deployment gate. With a token, every failure raises
    ServiceNowError. See docs/adr/0001-the-gate-fails-closed.md.
    """

    def __init__(self, config: CABConfig, transport: httpx.BaseTransport | None = None) -> None:
        self.base_url = config.servicenow_url.rstrip("/")
        self.token = config.servicenow_token
        self.timeout = 30
        self.transport = transport

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        headers = {"Authorization": f"Bearer {self.token}", "Accept": "application/json"}
        try:
            with httpx.Client(timeout=self.timeout, transport=self.transport) as client:
                response = client.request(
                    method, f"{self.base_url}{path}", headers=headers, **kwargs
                )
                response.raise_for_status()
                return response.json().get("result")
        except (httpx.HTTPError, ValueError, AttributeError) as exc:
            raise ServiceNowError(f"ServiceNow {method} {path} failed: {exc}") from exc

    def _find(self, ticket: str) -> dict[str, Any]:
        rows = self._request(
            "GET",
            "/api/now/table/change_request",
            params={
                "sysparm_query": f"number={ticket}",
                "sysparm_fields": "sys_id,number,state,approval,sys_updated_on,sys_updated_by",
                "sysparm_limit": 2,
            },
        )
        if not isinstance(rows, list) or len(rows) != 1 or rows[0].get("number") != ticket:
            raise ServiceNowError(f"Change request {ticket} was not found in ServiceNow")
        return rows[0]

    def submit_change(self, request: ChangeRequest) -> str:
        """Submit a change request and return its ticket number."""
        if not self.token:
            return _sample_ticket()
        result = self._request(
            "POST",
            "/api/now/table/change_request",
            json={
                "short_description": (
                    f"[{request.risk_level.upper()}] {request.service_name} "
                    f"{request.environment} deployment"
                ),
                "description": request.executive_summary,
                "risk": _map_risk_level(request.risk_level),
                "category": "Software",
                "assignment_group": request.service_name,
                "backout_plan": request.rollback_plan,
                "u_cab_request_id": request.request_id,
                "u_risk_score": str(request.risk_score),
                "u_affected_services": ", ".join(request.affected_services),
                "u_compliance_notes": request.compliance_notes,
            },
        )
        number = result.get("number") if isinstance(result, dict) else None
        if not number:
            raise ServiceNowError("ServiceNow accepted the change but returned no ticket number")
        return str(number)

    def get_approval_status(self, snow_ticket: str) -> ApprovalStatus:
        """Read the approval state of a change request."""
        if not self.token:
            return ApprovalStatus(
                request_id=snow_ticket,
                snow_ticket=snow_ticket,
                status="unverified",
                comments=["Sample mode: ServiceNow is not configured, so nothing was checked."],
            )
        row = self._find(snow_ticket)
        status = _map_approval(str(row.get("approval", "")), str(row.get("state", "")))
        decided = status in ("approved", "rejected")
        return ApprovalStatus(
            request_id=snow_ticket,
            snow_ticket=snow_ticket,
            status=status,
            approved_by=str(row.get("sys_updated_by", "")) if decided else "",
            approved_at=str(row.get("sys_updated_on", "")) if decided else "",
        )


def _sample_ticket() -> str:
    return f"SAMPLE-{uuid.uuid4().hex[:8].upper()}"


def _map_risk_level(level: str) -> str:
    # change_request.risk choices: 2 High, 3 Moderate, 4 Low
    return {"low": "4", "medium": "3", "high": "2", "critical": "2"}.get(level, "2")


def _map_approval(approval: str, state: str) -> str:
    """Map the approval and state columns to one status.

    The approval column carries the decision. State only says where the change is
    in its lifecycle: 3 is Closed and 4 is Canceled, and neither may be deployed.
    """
    if state in ("3", "4"):
        return "closed"
    if approval == "approved":
        return "approved"
    if approval == "rejected":
        return "rejected"
    return "pending"
