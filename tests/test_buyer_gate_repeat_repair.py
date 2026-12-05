"""Rehearse repeated repair acceptance with the same checker and distinct buyer pins.

All cases are fictional. Pins test submitted bytes, not execution or freshness.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CHECKER = Path(__file__).resolve().parents[1] / "buyer-gate/check.py"


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def digest(value):
    return hashlib.sha256(value).hexdigest()


def fixture(version, repair):
    return {"workflow": "synthetic-invoice-routing", "version": version,
            "repair": repair, "environment": "synthetic_staging",
            "checks": {"no_duplicate_invoice": True, "route_correct": True}}


def buyer_policy(expected):
    return encode({
        "schema": "agent-economy.buyer-gate/1",
        "requirements": [
            {"id": "version", "type": "json_pointer_equals", "path": "evidence.json",
             "pointer": "/version", "expected": expected["version"]},
            {"id": "repair", "type": "json_pointer_equals", "path": "evidence.json",
             "pointer": "/repair", "expected": expected["repair"]},
            {"id": "fixture_bytes", "type": "file_sha256", "path": "evidence.json",
             "expected_sha256": digest(encode(expected))},
        ],
    })


@unittest.skipUnless(os.name == "posix", "reviewed checker requires POSIX")
class RepeatRepairTests(unittest.TestCase):
    def test_second_repair_requires_its_own_buyer_policy(self):
        first = fixture("v2", "repair-001")
        second = fixture("v3", "repair-002")
        p1, p2 = buyer_policy(first), buyer_policy(second)
        self.assertNotEqual(digest(p1), digest(p2))
        regressed = dict(second, checks={"no_duplicate_invoice": False, "route_correct": True})
        cases = [
            ("first_valid", p1, digest(p1), first, True),
            ("second_valid", p2, digest(p2), second, True),
            ("old_evidence", p2, digest(p2), first, False),
            ("old_policy_substituted", p1, digest(p2), first, False),
            ("second_repair_regression", p2, digest(p2), regressed, False),
        ]
        with tempfile.TemporaryDirectory(prefix="repeat-repair-") as temp:
            root = Path(temp).resolve()
            for name, policy, pin, evidence, expected in cases:
                with self.subTest(case=name):
                    case = root / name
                    case.mkdir(mode=0o700)
                    data = case / "data"
                    data.mkdir(mode=0o700)
                    (case / "policy.json").write_bytes(policy)
                    (data / "evidence.json").write_bytes(encode(evidence))
                    report = case / "report.json"
                    run = subprocess.run(
                        [sys.executable, "-I", str(CHECKER), str(case / "policy.json"),
                         "--root", str(data), "--policy-sha256", pin, "--json-out", str(report)],
                        capture_output=True, timeout=20,
                        env={"PATH": os.defpath, "LANG": "C.UTF-8"},
                    )
                    self.assertEqual(run.returncode == 0, expected, run.stderr)
                    result = json.loads(report.read_bytes())
                    self.assertIs(result["local_checks_passed"], expected)
                    for flag in ("buyer_identity_verified", "agent_execution_verified",
                                 "source_freshness_verified", "independent_provenance_verified",
                                 "payment_verified"):
                        self.assertIs(result[flag], False)
