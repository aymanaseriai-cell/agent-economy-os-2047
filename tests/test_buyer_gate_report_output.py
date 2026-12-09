import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'buyer-gate'))
from check import write_new_report, GateError, SCHEMA


class ReportOutputTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.output = self.root / 'report.json'
        self.payload = '{"local_checks_passed":true}\n'

    def test_new_file_complete_and_private(self):
        write_new_report(self.output, self.payload)
        self.assertEqual(self.output.read_text(), self.payload)
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)
        self.assertEqual(list(self.root.iterdir()), [self.output])

    def test_existing_regular_file_unchanged(self):
        self.output.write_text('previous')
        with self.assertRaises(FileExistsError):
            write_new_report(self.output, self.payload)
        self.assertEqual(self.output.read_text(), 'previous')
        self.assertEqual(list(self.root.iterdir()), [self.output])

    def test_symlink_target_unchanged(self):
        target = self.root / 'protected'
        target.write_text('original')
        self.output.symlink_to(target)
        with self.assertRaises(FileExistsError):
            write_new_report(self.output, self.payload)
        self.assertEqual(target.read_text(), 'original')
        self.assertTrue(self.output.is_symlink())

    def test_hardlink_target_unchanged(self):
        target = self.root / 'protected'
        target.write_text('original')
        os.link(target, self.output)
        with self.assertRaises(FileExistsError):
            write_new_report(self.output, self.payload)
        self.assertEqual(target.read_text(), 'original')

    def test_symlink_directory_rejected(self):
        target = self.root / 'actual'
        target.mkdir()
        alias = self.root / 'alias'
        alias.symlink_to(target, target_is_directory=True)
        with self.assertRaises(OSError):
            write_new_report(alias / 'report.json', self.payload)
        self.assertEqual(list(target.iterdir()), [])

    def test_missing_directory_not_created(self):
        with self.assertRaises(OSError):
            write_new_report(self.root / 'missing' / 'report.json', self.payload)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_publish_failure_cleans_temp(self):
        with patch('check.os.fsync', side_effect=OSError('synthetic failure')):
            with self.assertRaises((GateError, OSError)):
                write_new_report(self.output, self.payload)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_concurrent_publishers_only_one_wins(self):
        from concurrent.futures import ThreadPoolExecutor
        def publish(value):
            try:
                write_new_report(self.output, value)
                return value
            except FileExistsError:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(publish, ['one', 'two']))
        winners = [value for value in results if value is not None]
        self.assertEqual(len(winners), 1)
        self.assertEqual(self.output.read_text(), winners[0])
        self.assertEqual(list(self.root.iterdir()), [self.output])

    def test_cli_output_failure_never_prints_pass_or_writes_summary(self):
        artifact = self.root / 'artifact.txt'
        artifact.write_text('ok')
        policy = self.root / 'policy.json'
        policy.write_text(json.dumps({'schema': SCHEMA, 'requirements': [
            {'id': 'present', 'type': 'file_exists', 'path': 'artifact.txt'}]}))
        pin = hashlib.sha256(policy.read_bytes()).hexdigest()
        summary = self.root / 'summary.txt'
        self.output.symlink_to(artifact)
        result = subprocess.run([sys.executable, str(ROOT / 'buyer-gate/check.py'),
            str(policy), '--root', str(self.root), '--policy-sha256', pin,
            '--json-out', str(self.output)], env={**os.environ, 'GITHUB_STEP_SUMMARY': str(summary)},
            capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertIn('REPORT_OUTPUT_FAILED', result.stderr)
        self.assertFalse(summary.exists())
        self.assertEqual(artifact.read_text(), 'ok')
