"""Synthetic-only, offline tests; no real messaging endpoints."""
import importlib.util
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

MODULE = Path(__file__).resolve().parents[1] / "examples/cutover-delivery-evidence/run.py"
spec = importlib.util.spec_from_file_location("cutover_delivery_evidence", MODULE)
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)


class DeliveryEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = lab.run_all()
        cls.cases = {r["case"]: r for r in cls.report["cases"]}

    def test_same_final_rows(self):
        self.assertEqual(len({json.dumps(c["final_order_rows"]) for c in self.cases.values()}), 1)
        self.assertTrue(all(c["order_row_comparison_passes"] for c in self.cases.values()))

    def test_normal(self):
        self.assertEqual(self.cases["normal"]["effect_check"]["decision"], "PASS_THIS_FIXTURE_CHECK")

    def test_lost_ack_does_not_erase_accepted_effect(self):
        r = self.cases["lost_ack_delayed_replay"]
        self.assertEqual(r["effect_check"]["decision"], "PASS_THIS_FIXTURE_CHECK")
        self.assertEqual(r["attempts"][0]["outcome"], "ack_timeout_after_accept")
        self.assertEqual(r["effect_check"]["attempt_count"], 5)
        self.assertEqual(r["effect_check"]["accepted_count"], 3)

    def test_delayed_replay_suppressed_after_restart(self):
        r = self.cases["lost_ack_delayed_replay"]
        self.assertEqual([a["outcome"] for a in r["attempts"][1:3]], ["already_accepted"]*2)

    def test_distinct_order_and_message_type_preserved(self):
        r = self.cases["lost_ack_delayed_replay"]
        self.assertEqual({(a["order_id"], a["message_type"]) for a in r["accepted_deliveries"]}, set(lab.EXPECTED))

    def test_pre_accept_failure_can_retry(self):
        r = self.cases["failure_before_accept_retry"]
        self.assertEqual(r["effect_check"]["accepted_count"], 3)
        self.assertEqual(r["effect_check"]["decision"], "PASS_THIS_FIXTURE_CHECK")

    def test_duplicate_accepted_holds(self):
        r = self.cases["duplicate_accepted"]
        self.assertEqual(r["effect_check"]["findings"], [{"key": ["DEMO-318", "confirmation"], "expected": 1, "accepted": 2}])

    def test_missing_holds(self):
        r = self.cases["missing_confirmation"]
        self.assertEqual(r["effect_check"]["decision"], "HOLD")
        self.assertEqual(r["effect_check"]["findings"][0]["accepted"], 0)

    def test_unexpected_holds(self):
        self.assertEqual(self.cases["unexpected_message"]["effect_check"]["findings"][-1]["expected"], 0)

    def test_balanced_duplicate_missing_same_count_fails(self):
        r = self.cases["balanced_duplicate_missing"]
        self.assertEqual(r["effect_check"]["accepted_count"], 3)
        self.assertEqual(r["effect_check"]["decision"], "HOLD")
        self.assertEqual(len(r["effect_check"]["findings"]), 2)

    def test_concurrent_two_workflows(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/"sink.sqlite"; lab.SyntheticSink(f)
            def attempt(i): return lab.SyntheticSink(f).attempt(lab.EXPECTED[0], "old" if i%2==0 else "replacement", f"race-{i}")
            with ThreadPoolExecutor(max_workers=8) as pool:
                results = list(pool.map(attempt, range(24)))
            self.assertEqual(results.count("accepted"), 1)
            self.assertEqual(results.count("already_accepted"), 23)
            e=lab.SyntheticSink(f).evidence()
            self.assertEqual(len(e["attempts"]), 24); self.assertEqual(len(e["accepted_deliveries"]), 1)

    def test_duplicate_attempt_id_does_not_mutate(self):
        with tempfile.TemporaryDirectory() as d:
            s=lab.SyntheticSink(Path(d)/"sink.sqlite")
            s.attempt(lab.EXPECTED[0],"old","X")
            with self.assertRaises(sqlite3.IntegrityError): s.attempt(lab.EXPECTED[1],"replacement","X")
            self.assertEqual(len(s.evidence()["accepted_deliveries"]),1)

    def test_cli_actual_entrypoint(self):
        report=json.loads(subprocess.check_output([sys.executable, "-I", str(MODULE)], text=True, timeout=30))
        self.assertIs(report["fictional"], True)
        self.assertIs(report["release_authorized"], False)
        self.assertIs(report["real_payment_verified"], False)
        self.assertEqual(len(report["cases"]), 7)
        self.assertTrue(all(c["effect_check"]["real_delivery_verified"] is False for c in report["cases"]))


if __name__ == "__main__":
    unittest.main()
