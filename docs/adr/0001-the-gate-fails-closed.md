# ADR 0001: The approval gate fails closed

**Status:** Accepted
**Date:** 2026-12-30

## Context

The ServiceNow client fell back to mock data on any error, and the mock approval said "approved". A network failure, an expired token or a ticket that does not exist all opened the production gate. So did running without a token. The state mapping made it worse: it read legacy state 1 (Open) as approved and state 3 (Closed) as rejected, and ignored the `approval` column that carries the decision.

## Decision

1. With a token, any failure raises `ServiceNowError`. The gate answers 502 and the deployment stays blocked.
2. Without a token, submissions get a `SAMPLE-` ticket and every status is `unverified`. Sample mode cannot open the gate.
3. The decision comes from the `approval` column. Closed and canceled changes are never deployable.
4. A CAB package does not claim test evidence it was not given.
5. The client cannot approve a change. Approval belongs in ServiceNow, with the approver's own identity.

## Consequences

An outage in ServiceNow now stops production deployments that go through this gate. That is the intended behavior for a change control. Teams need a documented break-glass path, which this repository does not provide.
