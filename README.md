# cab-automation

> Change Advisory Board automation — AI-generated CAB packages, risk scoring, and deployment gates for regulated financial services.

![CI](https://github.com/brianpelow/cab-automation/actions/workflows/ci.yml/badge.svg)
![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.12+-green.svg)

## Overview

`cab-automation` eliminates the manual bottleneck in regulated change management.
Instead of engineers filling out Word document templates, the control plane
generates CAB request packages automatically from git diffs, Service Registry
dependency data, and CI pipeline results — then blocks deployment until approval
is received from ServiceNow.

Built for platform engineering teams in regulated financial services and
manufacturing where change management is a top SOX ITGC and PCI-DSS audit
finding area.

## The problem

Manual CAB process in regulated organizations:
- Engineers fill out Word templates from memory
- Risk scores are subjective and inconsistent
- Dependency maps are outdated or missing
- 2-5 day approval cycle blocks delivery
- Teams game the system or skip changes entirely
- Results in SOX audit findings

## The solution

```
git push
  -> image governance pipeline validates and builds
  -> cab-automation generates a CAB package from the git diff and service context
  -> cab-automation scores risk from fixed rules
  -> cab-automation submits to ServiceNow
  -> Deployment blocked until CAB approval received
```

## Components

| Component | Description |
|-----------|-------------|
| Risk Scorer | Rule-based risk score, 0-100, from service tier, blast radius, error budget, change type, deploy window, incident history and diff size |
| CAB Package Generator | AI-generated change request with executive summary, rollback plan, SLO impact |
| ServiceNow Client | Submits changes and reads approvals through the Table API. Runs on labelled sample data without a token |
| Approval Gate | FastAPI deployment gate. Fails closed: if approval cannot be read, the deployment is blocked |
| Emergency Handler | Creates an emergency change linked to an incident ID |
| CAB CLI | cab submit, cab status, cab emergency |

## Risk scoring factors

| Factor | Weight | Description |
|--------|--------|-------------|
| Service tier | High | T1 payment services score higher than T3 internal tools |
| Blast radius | High | Number of downstream dependent services |
| Error budget | High | Less remaining budget raises the score |
| Change type | Medium | New feature vs dependency update vs config change |
| Deploy time | Medium | Friday deploys score higher than Tuesday morning |
| Incident history | Medium | Recent incidents increase risk score |

## Quick start

```bash
pip install git+https://github.com/brianpelow/cab-automation

cab submit --service payments-api --diff ./changes.diff --env production
cab status --ticket CHG0012345
cab emergency --service payments-api --incident INC0098765
```

## Modes

| | No `SNOW_TOKEN` | With `SNOW_URL` and `SNOW_TOKEN` |
|---|---|---|
| `cab submit` | Returns a `SAMPLE-` ticket | Creates a change request |
| Approval status | Always `unverified` | Read from the `approval` column |
| Gate | Never opens for production | Opens only on `approved` |
| ServiceNow error | Not applicable | Gate returns 502 and blocks |

The CLI uses sample service context (tier, dependencies, error budget). Replace `_mock_service_context` with your registry lookup before relying on a score. `OPENROUTER_API_KEY` is optional and only changes the wording of the executive summary, never the score.

## Contributing

See CONTRIBUTING.md.

## License

Apache 2.0
