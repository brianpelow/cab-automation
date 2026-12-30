# Changelog

## [Unreleased]

## 2026-12-30

### Fixed
- **The deployment gate approved tickets it could not verify.** Any ServiceNow error, an unknown ticket or a missing token fell back to sample data that said "approved". The gate now fails closed.
- ServiceNow states were mapped wrongly, and the `approval` field that holds the decision was ignored.
- Ticket IDs in sample mode changed on every run.
- CAB packages claimed test evidence nobody had supplied.
- Control references corrected: SOC 2 CC8.1 for change management, PCI DSS 6.5.1.

### Changed
- Failed ServiceNow calls return 502.

### Added
- Security policy.

### Security
- GitHub Actions are pinned to commit hashes, and workflows run with read-only tokens unless a job needs more.
- The dependency lock file is committed, checked in CI and refreshed.

## [0.1.0] - 2026-04-20

### Added
- OPA-based risk scorer with 6 scoring factors
- CAB package generator with AI executive summary
- Mock ServiceNow ITSM client
- Approval gate FastAPI service
- Emergency change handler for P0 incidents
- CLI with submit, status, approve, and emergency commands
- Full test suite
