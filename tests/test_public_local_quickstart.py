"""Public static quickstart: exercise both documented commands on bundled fixtures."""
from html.parser import HTMLParser
from pathlib import Path
import hashlib
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PIN = "c5975a5a7d21fc9cfa78412e43452abd8c8c5012c2c36bdd996843a0569d675b"

class Commands(HTMLParser):
    def __init__(self):
        super().__init__()
        self.commands = {}
        self.current = None
        self.links = []
        self.tags = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append(tag)
        if tag == "a":
            self.links.append(attrs.get("href"))
        if tag == "code" and attrs.get("id") in ("quickstart-pass", "quickstart-reject"):
            self.current = attrs["id"]
            if self.current in self.commands:
                raise AssertionError("duplicate quickstart command")
            self.commands[self.current] = ""
    def handle_data(self, data):
        if self.current:
            self.commands[self.current] += data
    def handle_endtag(self, tag):
        if tag == "code":
            self.current = None

class PublicLocalQuickstart(unittest.TestCase):
    def test_commands_and_limits(self):
        html = (ROOT / "docs/index.html").read_text(encoding="utf-8")
        parser = Commands()
        parser.feed(html)
        self.assertIn("#local-quickstart", parser.links)
        self.assertIn("https://github.com/aymanaseriai-cell/agent-economy-os-2047/archive/9fea44ad5b3a213a2a3f0ee1de688e2411d3cf0f.zip", parser.links)
        self.assertEqual(set(parser.commands), {"quickstart-pass", "quickstart-reject"})
        for tag in ("script", "form", "iframe"):
            self.assertNotIn(tag, parser.tags)
        for directive in ("default-src 'none'", "connect-src 'none'", "form-action 'none'"):
            self.assertIn(directive, html)
        self.assertEqual(hashlib.sha256((ROOT / "examples/buyer-gate/policy.json").read_bytes()).hexdigest(), PIN)
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            shutil.copytree(ROOT / "buyer-gate", work / "buyer-gate")
            shutil.copytree(ROOT / "examples/buyer-gate", work / "examples/buyer-gate")
            for label, digest, filename, code, passed in [
                ("quickstart-pass", PIN, "buyer-gate-report.json", 0, True),
                ("quickstart-reject", "0" * 64, "buyer-gate-rejected.json", 1, False),
            ]:
                args = shlex.split(parser.commands[label])
                self.assertEqual(args, ["python", "buyer-gate/check.py", "examples/buyer-gate/policy.json",
                    "--policy-sha256", digest, "--root", "examples/buyer-gate", "--json-out", filename])
                result = subprocess.run([sys.executable, *args[1:]], cwd=work, capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, code, result.stderr)
                report = json.loads((work / filename).read_text(encoding="utf-8"))
                self.assertIs(report["policy_pin_matched"], passed)
                self.assertIs(report["local_checks_passed"], passed)
                self.assertIs(report["payment_verified"], False)

if __name__ == "__main__":
    unittest.main()
