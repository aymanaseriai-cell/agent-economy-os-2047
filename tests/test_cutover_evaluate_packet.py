"""End-to-end synthetic partner packet evaluation."""
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / "examples/cutover-rehearsal"
EXPORT = runpy.run_path(str(ROOT / "blind_packet.py"))
EVALUATE = runpy.run_path(str(ROOT / "evaluate_packet.py"))
SCORE = runpy.run_path(str(ROOT / "score_packet.py"))


@unittest.skipUnless(os.name == "posix", "reviewed checker requires POSIX")
class EvaluatePacketTests(unittest.TestCase):
    def test_decisions_do_not_require_answer_key(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "packet"
            packet = EXPORT["export_packet"](root)
            private = root / "facilitator-only"
            key_path = private / "answer-key.json"
            key_bytes = key_path.read_bytes()
            key = json.loads(key_bytes)
            key_path.unlink()
            evaluate = EVALUATE["evaluate"]
            policy = private / "policy.json"
            with self.assertRaises(ValueError):
                evaluate(packet, policy, "0" * 64, 0)
            actual = evaluate(packet, policy, key["policy_sha256"], 0)
            key_path.write_bytes(key_bytes)
            result = SCORE["compare"](root, actual, actual)
            self.assertEqual(len(actual["decisions"]), 9)
            self.assertEqual(result["buyer_gate"]["false_accepts"], 0)
            self.assertEqual(result["buyer_gate"]["false_rejects"], 0)
            self.assertIs(result["revenue_verified"], False)
