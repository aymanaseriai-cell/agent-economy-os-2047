"""Offline launcher contract tests; no external commands are executed."""
import unittest
import tempfile
from pathlib import Path
import launch

class LauncherTests(unittest.TestCase):
    def test_distinct_ports_and_volumes(self):
        for tool, (name, _, _, _) in launch.SERVICES.items():
            pin = name + "@sha256:" + "a"*64
            a = launch.command(tool, pin, "aeonomy", ".")
            b = launch.command(tool, pin, "aseri-systems", ".")
            for flag in ("-p", "-v", "--name"):
                self.assertNotEqual(a[a.index(flag)+1], b[b.index(flag)+1])
            self.assertTrue(a[a.index("-p")+1].startswith("127.0.0.1:"))
            self.assertTrue(b[b.index("-p")+1].startswith("127.0.0.1:"))
    def test_reject_unpinned_images(self):
        for tool in launch.SERVICES:
            with self.assertRaises(ValueError):
                launch.command(tool, "latest", "aeonomy", ".")
    def test_reject_unpinned_packages(self):
        with self.assertRaises(ValueError):
            launch.command("playwright-mcp", "latest", "aeonomy", ".")
    def test_gitleaks_readonly(self):
        cmd = launch.command("gitleaks", "zricethezav/gitleaks@sha256:"+"a"*64, "aeonomy", ".")
        self.assertIn("--network=none",cmd)
        self.assertIn("--redact",cmd)
        self.assertTrue(cmd[cmd.index("-v")+1].endswith(":ro"))
    def test_windmill_missing_config(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                launch.command("windmill", "", "aeonomy", folder)
    def test_nine_tools(self):
        self.assertEqual(len(set(launch.TOOLS)),9)

if __name__ == "__main__":
    unittest.main()
