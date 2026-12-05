"""Run the fixed synthetic cutover comparison in normal repository CI."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.name == "posix", "reviewed checker requires POSIX")
class CutoverRehearsalTests(unittest.TestCase):
    def test_fixed_synthetic_decisions(self):
        run = subprocess.run(
            [sys.executable, "-I", str(ROOT / "examples/cutover-rehearsal/run.py")],
            cwd=ROOT, capture_output=True, text=True, timeout=90,
            env={"PATH": os.defpath, "LANG": "C.UTF-8"},
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        report = json.loads(run.stdout)
        self.assertIs(report["synthetic_only"], True)
        self.assertIs(report["commercial_revenue_verified"], False)
        self.assertIs(report["release_authorized"], False)
        cases = {case["case"]: case for case in report["cases"]}
        self.assertEqual(len(report["cases"]), 9)
        self.assertEqual(len(cases), 9)
        self.assertEqual([name for name, case in cases.items()
                          if case["buyer_policy_checks_pass"] is True], ["matching"])
        for name in ("extra_event_false_count", "extra_duplicate_false_count"):
            with self.subTest(case=name):
                self.assertIs(cases[name]["count_only_accepts"], True)
                self.assertIs(cases[name]["buyer_policy_checks_pass"], False)
                self.assertIn("exact_fixture_bytes", cases[name]["failed_requirements"])
