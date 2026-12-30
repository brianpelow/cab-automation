"""Nightly agent — generates sample CAB packages and validates risk scoring."""

from __future__ import annotations

import json
import sys
from datetime import UTC, date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

REPO_ROOT = Path(__file__).parent.parent

# A fixed Tuesday morning, so the samples change only when the scoring rules do.
SAMPLE_TIME = datetime(2026, 1, 6, 14, 0, tzinfo=UTC)


def run_sample_cabs() -> None:
    from cab.core.config import CABConfig
    from cab.generator.package import generate_cab_package
    from cab.models.change import ServiceContext, service_number
    from cab.scorer.risk import score_change

    config = CABConfig()

    scenarios = [
        ("payments-api", 1, ["mobile-app", "web-frontend", "reporting"], 15.0, "standard", 120),
        ("fx-rate-service", 1, ["payments-api", "trading-engine"], 72.5, "dependency-update", 45),
        ("notification-service", 2, ["mobile-app"], 88.0, "new-feature", 200),
    ]

    results = []
    for svc_name, tier, downstream, budget, change_type, diff_lines in scenarios:
        svc = ServiceContext(
            service_id=f"SVC-{service_number(svc_name):05d}",
            service_name=svc_name,
            owner=f"team-{svc_name.split('-')[0]}@example.com",
            tier=tier,
            downstream_services=downstream,
            error_budget_remaining=budget,
            recent_incident_count=0,
        )
        risk = score_change(svc, change_type, diff_lines, config, now=SAMPLE_TIME)
        package = generate_cab_package(
            svc,
            f"Routine {change_type} deployment of {svc_name}",
            risk,
            "production",
            change_type,
            config,
        )
        results.append(
            {
                "service": svc_name,
                "risk_score": risk.total,
                "risk_level": risk.level,
                "request_id": package.request_id,
                "change_type": change_type,
            }
        )

    out = REPO_ROOT / "docs" / "nightly-cab-samples.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(
        json.dumps(
            {
                "generated_at": datetime.now(UTC).isoformat(),
                "source": "sample",
                "date": date.today().isoformat(),
                "sample_requests": results,
            },
            indent=2,
        )
    )
    print(f"[agent] Generated {len(results)} sample CAB packages")
    for r in results:
        print(f"  {r['service']}: {r['risk_level']} ({r['risk_score']}/100)")


if __name__ == "__main__":
    print(f"[agent] Starting nightly agent - {date.today().isoformat()}")
    run_sample_cabs()
    print("[agent] Done.")
