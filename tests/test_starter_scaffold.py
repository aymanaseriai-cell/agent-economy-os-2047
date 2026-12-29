import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCAFFOLD = ROOT / "tools" / "starter_scaffold.py"


class StarterScaffoldTests(unittest.TestCase):
    def test_generates_bounded_files_and_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "starter"
            result = subprocess.run(
                [sys.executable, str(SCAFFOLD), "--output", str(output)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            summary = json.loads(result.stdout)
            self.assertEqual(summary["output"], str(output.resolve()))

            policy_path = output / ".buyer" / "approved-policy.json"
            policy = json.loads(policy_path.read_text(encoding="utf-8"))
            self.assertEqual(policy["schema"], "agent-economy.buyer-gate/1")
            self.assertEqual(len(policy["requirements"]), 1)
            self.assertEqual(policy["requirements"][0]["type"], "text_contains")

            workflow = (output / ".github" / "workflows" / "buyer-gate.yml").read_text(
                encoding="utf-8"
            )
            self.assertIn("permissions:", workflow)
            self.assertIn("contents: read", workflow)
            self.assertIn("actions/checkout@11d5960a326750d5838078e36cf38b85af677262", workflow)
            self.assertIn("persist-credentials: false", workflow)
            self.assertIn("actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02", workflow)
            self.assertIn("YOUR_REVIEWED_COMMIT_SHA", workflow)
            self.assertIn("YOUR_SEPARATELY_PINNED_POLICY_SHA256", workflow)
            self.assertTrue((output / "handoff.txt").is_file())

    def test_refuses_to_overwrite_existing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "starter"
            output.mkdir()
            readme = output / "README.md"
            readme.write_text("keep this file\n", encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(SCAFFOLD), "--output", str(output)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )

            self.assertEqual(result.returncode, 2)
            self.assertIn("OUTPUT_FILES_ALREADY_EXIST", result.stderr)
            self.assertEqual(readme.read_text(encoding="utf-8"), "keep this file\n")
            self.assertFalse((output / ".buyer").exists())

    def test_preflights_blocked_parent_before_writing_any_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "starter"
            output.mkdir()
            blocked_parent = output / ".github"
            blocked_parent.write_text("preserve this file\n", encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(SCAFFOLD), "--output", str(output)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )

            self.assertEqual(result.returncode, 2)
            self.assertIn("OUTPUT_PARENT_NOT_DIRECTORY", result.stderr)
            self.assertEqual(
                blocked_parent.read_text(encoding="utf-8"), "preserve this file\n"
            )
            self.assertFalse((output / ".buyer").exists())


if __name__ == "__main__":
    unittest.main()
