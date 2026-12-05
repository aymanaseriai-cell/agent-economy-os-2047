#!/usr/bin/env python3
"""Synthetic cutover decision rehearsal, not independent production assurance.

Run from the reviewed repository checkout on Linux:
    python3 examples/cutover-rehearsal/run.py

The buyer's expected results are fixed before the synthetic producer results.
A count-only check misses duplicate/missing events with unchanged total count.
The gate checks declared evidence bytes against the fixed buyer policy; it
does not independently collect logs or prove execution, provenance or payment.
The exact-byte requirement is appropriate only for this fixed canonical fixture;
semantically equivalent but differently serialized JSON is intentionally rejected.
No real data, network, credentials, customer access, or payment is involved.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from collections import Counter

CHECKER = Path(__file__).resolve().parents[2] / "buyer-gate/check.py"
EXPECTED = [{"id": "order-A", "units": 10}, {"id": "order-B", "units": 20},
            {"id": "order-C", "units": 30}]


def encode(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode()


def policy():
    requirements = [{"id": "evidence_present", "type": "file_exists", "path": "evidence.json"}]
    for key, expected in [("source_version", "old-1"), ("target_version", "new-2"),
                          ("target_environment", "synthetic_staging"), ("event_count", 3),
                          ("rollback_rehearsed", True)]:
        requirements.append({"id": key, "type": "json_pointer_equals",
                             "path": "evidence.json", "pointer": "/" + key,
                             "expected": expected})
    for i, event in enumerate(EXPECTED):
        for key, value in event.items():
            requirements.append({"id": f"event_{i}_{key}", "type": "json_pointer_equals",
                                 "path": "evidence.json", "pointer": f"/events/{i}/{key}",
                                 "expected": value})
    # Scalar pointers alone cannot prove that no additional events exist.
    # For this fixed fixture the buyer can also pin all expected canonical bytes.
    requirements.append({"id": "exact_fixture_bytes", "type": "file_sha256",
                         "path": "evidence.json",
                         "expected_sha256": hashlib.sha256(encode(evidence(EXPECTED))).hexdigest()})
    return {"schema": "agent-economy.buyer-gate/1", "requirements": requirements}


def evidence(events, **overrides):
    return {"source_version": "old-1", "target_version": "new-2",
            "target_environment": "synthetic_staging", "rollback_rehearsed": True,
            "event_count": len(events), "events": events, **overrides}


def synthetic_cases():
    return [
        ("matching", evidence(EXPECTED), True, True),
        ("duplicate_missing_equal_count", evidence([EXPECTED[0], EXPECTED[0], EXPECTED[2]]), True, False),
        ("wrong_output_equal_count", evidence([EXPECTED[0], {"id": "order-B", "units": 21}, EXPECTED[2]]), True, False),
        ("wrong_target_version", evidence(EXPECTED, target_version="old-1"), True, False),
        ("rollback_not_rehearsed", evidence(EXPECTED, rollback_rehearsed=False), True, False),
        ("missing_event", evidence(EXPECTED[:2]), False, False),
        ("extra_event_false_count", evidence(EXPECTED + [{"id": "order-D", "units": 40}], event_count=3), True, False),
        ("extra_duplicate_false_count", evidence(EXPECTED + [EXPECTED[0]], event_count=3), True, False),
        ("wrong_target_environment", evidence(EXPECTED, target_environment="other"), True, False),
    ]
def main():
    cases = synthetic_cases()
    results = []
    policy_bytes = encode(policy())
    # Pin the fixed synthetic policy before writing any case output.
    pin = hashlib.sha256(policy_bytes).hexdigest()
    with tempfile.TemporaryDirectory(prefix="buyer-cutover-") as tmp:
        trusted = Path(tmp).resolve()
        p = trusted / "policy.json"
        p.write_bytes(policy_bytes)
        for name, report, expected_baseline, expected_gate in cases:
            root = trusted / name
            root.mkdir(mode=0o700)
            (root / "evidence.json").write_bytes(encode(report))
            destination = trusted / (name + "-gate.json")
            run = subprocess.run([sys.executable, "-I", str(CHECKER), str(p),
                                  "--root", str(root), "--policy-sha256", pin,
                                  "--json-out", str(destination)], capture_output=True,
                                 timeout=20, env={"PATH": os.defpath, "LANG": "C.UTF-8"})
            result = json.loads(destination.read_bytes())
            gate = result.get("local_checks_passed")
            baseline = report["event_count"] == len(EXPECTED)
            if gate is not expected_gate or baseline is not expected_baseline or run.returncode != (0 if expected_gate else 1):
                raise RuntimeError("Unexpected result: " + name)
            for flag in ("buyer_identity_verified", "agent_execution_verified",
                         "source_freshness_verified", "independent_provenance_verified", "payment_verified"):
                if result.get(flag) is not False:
                    raise RuntimeError("Unexpected trust assertion: " + flag)
            ids = Counter(e["id"] for e in report["events"])
            results.append({"case": name, "count_only_accepts": baseline,
                            "buyer_policy_checks_pass": gate,
                            "fixture_duplicate_ids": [k for k, v in ids.items() if v > 1],
                            "fixture_missing_ids": sorted({e["id"] for e in EXPECTED} - set(ids)),
                            "failed_requirements": [x["id"] for x in result["results"] if x["result"] != "PASS"]})
    print(json.dumps({"synthetic_only": True, "policy_sha256": pin, "cases": results,
                      "commercial_revenue_verified": False, "release_authorized": False}, indent=2))


if __name__ == "__main__":
    main()
