"""Synthetic-only partner scoring tests; no measured customer data."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / "examples/cutover-rehearsal"
EXPORT = runpy.run_path(str(ROOT / "blind_packet.py"))
SCORER = runpy.run_path(str(ROOT / "score_packet.py"))


class ScorePacketTests(unittest.TestCase):
    def test_comparison_and_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "new"
            EXPORT["export_packet"](dest)
            key = json.loads((dest / "facilitator-only/answer-key.json").read_bytes())
            good = {"preparation_seconds": 20, "review_seconds": 10,
                    "decisions": [{"case_id": r["case_id"], "accept": r["expected_accept"]}
                                  for r in key["cases"]]}
            all_accept = dict(good, preparation_seconds=10, review_seconds=40,
                              decisions=[dict(r, accept=True) for r in good["decisions"]])
            compare = SCORER["compare"]
            out = compare(dest, all_accept, good)
            self.assertEqual(out["existing"]["false_accepts"], 8)
            self.assertEqual(out["buyer_gate"]["false_accepts"], 0)
            self.assertEqual(out["seconds_saved_including_setup"], 20)
            self.assertIs(out["pilot_signal"], True)
            self.assertIs(out["revenue_verified"], False)
            self.assertIs(compare(dest, good, good)["pilot_signal"], False)
            with self.assertRaises(ValueError):
                compare(dest, good, dict(good, decisions=good["decisions"][:-1]))
            with self.assertRaises(ValueError):
                compare(dest, good, dict(good, decisions=good["decisions"] + good["decisions"][:1]))
            with self.assertRaises(ValueError):
                compare(dest, good, dict(good, review_seconds=True))
            criteria = dest / "partner-packet/criteria.json"
            original = criteria.read_bytes()
            criteria.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "criteria bytes changed"):
                compare(dest, good, good)
            criteria.write_bytes(original)
            self.assertIs(compare(dest, good, good)["pilot_signal"], False)
            (dest / "partner-packet/case-01.json").write_text("{}")
            with self.assertRaises(ValueError):
                compare(dest, good, good)
