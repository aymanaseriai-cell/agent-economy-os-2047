import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCAFFOLD = ROOT / "tools" / "starter_scaffold.py"
DELIVERY = ROOT / "tools" / "starter_delivery.py"


class StarterDeliveryTests(unittest.TestCase):
    def test_generated_scaffold_can_be_rehearsed_locally(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "starter"
            subprocess.run(
                [sys.executable, str(SCAFFOLD), "--output", str(output)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=15,
                check=True,
            )
            report_path = Path(tmp) / "delivery-report.json"
            run = subprocess.run(
                [sys.executable, str(DELIVERY),
                 "--scaffold", str(output),
                 "--json-out", str(report_path)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertTrue(report["gate"]["local_checks_passed"])
            self.assertTrue(report["gate"]["policy_pin_matched"])
            self.assertEqual(
                report["policy_pin_source"],
                "computed_from_same_local_policy_file_for_rehearsal",
            )
            self.assertFalse(report["policy_pin_independently_held"])
            for field in report["claims"].values():
                self.assertFalse(field)


if __name__ == "__main__":
    unittest.main()
