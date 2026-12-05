"""Regression checks for the partner-only synthetic packet boundary."""
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXPORT = runpy.run_path(str(ROOT / "examples/cutover-rehearsal/blind_packet.py"))


class BlindPacketTests(unittest.TestCase):
    def test_packet_and_key_separation(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "new"
            packet = EXPORT["export_packet"](dest)
            private = dest / "facilitator-only"
            answer = json.loads((private / "answer-key.json").read_bytes())
            self.assertEqual(len(answer["cases"]), 9)
            self.assertEqual(sum(row["expected_accept"] for row in answer["cases"]), 1)
            expected_names = {f"case-{i:02d}.json" for i in range(1, 10)}
            expected_names.update(("criteria.json", "decisions.blank.json"))
            self.assertEqual({p.name for p in packet.iterdir()}, expected_names)
            for row in answer["cases"]:
                payload = (packet / (row["case_id"] + ".json")).read_bytes()
                self.assertEqual(hashlib.sha256(payload).hexdigest(), row["sha256"])
                self.assertNotIn("expected_accept", json.loads(payload))
            blank = json.loads((packet / "decisions.blank.json").read_bytes())
            self.assertTrue(all(row["accept"] is None for row in blank["decisions"]))
            self.assertEqual(hashlib.sha256((private / "policy.json").read_bytes()).hexdigest(),
                             answer["policy_sha256"])
            self.assertEqual(hashlib.sha256((packet / "criteria.json").read_bytes()).hexdigest(),
                             answer["criteria_sha256"])
            with self.assertRaises(FileExistsError):
                EXPORT["export_packet"](dest)
