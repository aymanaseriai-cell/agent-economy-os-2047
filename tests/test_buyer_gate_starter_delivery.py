"""Run the shipped demo through the actual CLI; no network, secrets or payment."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples" / "matrix-demo"
PIN = "ae7d7d0a4f151cd4e6751b035e945ea0559917aa5afa08413dad1fc3bc992b38"


class StarterDeliveryRehearsalTests(unittest.TestCase):
    def run_demo(self, case, pin=PIN):
        run = subprocess.run(
            [sys.executable, str(ROOT / "buyer-gate" / "check.py"),
             str(DEMO / "policy.json"), "--root", str(DEMO / case),
             "--policy-sha256", pin],
            cwd=ROOT, capture_output=True, text=True, timeout=15,
            check=False,
        )
        return run.returncode, json.loads(run.stdout)

    def test_shipped_pass_and_rejection(self):
        for case, expected in (("pass", 0), ("fail", 1)):
            with self.subTest(case=case):
                rc, report = self.run_demo(case)
                self.assertEqual(rc, expected)
                self.assertEqual(report["local_checks_passed"], expected == 0)
                self.assertTrue(report["policy_pin_matched"])
                self.assertEqual(report["checked"], 3)
                for field in ("buyer_identity_verified", "buyer_authority_verified",
                              "agent_execution_verified", "source_freshness_verified",
                              "independent_provenance_verified", "payment_verified"):
                    self.assertIs(report[field], False)
                if case == "fail":
                    self.assertEqual([r["id"] for r in report["results"]
                                      if r["result"] == "FAIL"], ["repair"])

    def test_wrong_pin_rejects_before_evaluating_output(self):
        rc, report = self.run_demo("pass", "0" * 64)
        self.assertEqual(rc, 1)
        self.assertEqual(report["errors"], ["POLICY_PIN_MISMATCH"])
        self.assertEqual(report["checked"], 0)
        self.assertFalse(report["local_checks_passed"])


if __name__ == "__main__":
    unittest.main()
