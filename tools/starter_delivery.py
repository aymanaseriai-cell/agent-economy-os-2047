#!/usr/bin/env python3
"""Run a bounded starter integration rehearsal and write a handoff report.

This script performs local file checks only. It does not contact buyers,
execute network code, collect secrets, or infer acceptance or payment.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path


def load_gate_check():
    module_path = Path(__file__).resolve().parents[1] / "buyer-gate" / "check.py"
    spec = importlib.util.spec_from_file_location("buyer_gate_standalone", module_path)
    if spec is None or spec.loader is None:
        raise ValueError("BUYER_GATE_IMPORT_FAILED")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.check


def policy_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rehearse(scaffold: Path) -> dict:
    policy = scaffold / ".buyer" / "approved-policy.json"
    if not policy.is_file():
        raise ValueError("MISSING_APPROVED_POLICY")

    expected = policy_sha256(policy)
    check = load_gate_check()
    gate = check(policy, scaffold, expected)
    report = {
        "schema": "agent-economy.starter-delivery-report/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scaffold": str(scaffold.resolve()),
        "policy_sha256": expected,
        "policy_pin_source": "computed_from_same_local_policy_file_for_rehearsal",
        "policy_pin_independently_held": False,
        "gate": gate,
        "claims": {
            "buyer_identity_verified": False,
            "buyer_authority_verified": False,
            "agent_execution_verified": False,
            "source_freshness_verified": False,
            "independent_provenance_verified": False,
            "payment_verified": False,
        },
        "trust_boundary": (
            "The policy digest is computed from this local file for rehearsal; "
            "it is not an independent buyer pin. This local pass/fail does not "
            "establish buyer authority, agent execution, source freshness, "
            "independent provenance, payment, or acceptance."
        ),
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a local starter integration rehearsal")
    parser.add_argument("--scaffold", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = rehearse(args.scaffold)
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"STARTER_DELIVERY_FAIL: {exc}", file=__import__("sys").stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["gate"]["local_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
