"""End-to-end local process tests; no network, secrets or external services."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / 'buyer-gate' / 'check.py'
FALSE_CLAIMS = ('buyer_identity_verified', 'buyer_authority_verified',
                'agent_execution_verified', 'source_freshness_verified',
                'independent_provenance_verified', 'payment_verified')


class BuyerGateCLIIntegration(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.artifact = self.root / 'result.json'
        self.artifact.write_bytes(b'{"ok":true,"count":2}')
        self.policy = self.root / 'policy.json'
        self.report = self.root / 'report.json'
        self.summary = self.root / 'summary.md'
        self.policy.write_text(json.dumps({'schema': 'agent-economy.buyer-gate/1',
            'requirements': [
                {'id': 'presence', 'type': 'file_exists', 'path': 'result.json'},
                {'id': 'content_hash', 'type': 'file_sha256', 'path': 'result.json',
                 'expected_sha256': hashlib.sha256(self.artifact.read_bytes()).hexdigest()},
                {'id': 'json_check', 'type': 'json_pointer_equals', 'path': 'result.json',
                 'pointer': '/ok', 'expected': True},
                {'id': 'text_check', 'type': 'text_contains', 'path': 'result.json',
                 'needle': '"count":2'}]}), encoding='utf-8')
        self.pin = hashlib.sha256(self.policy.read_bytes()).hexdigest()

    def invoke(self, pin=None, report=None):
        env = dict(os.environ, GITHUB_STEP_SUMMARY=str(self.summary))
        return subprocess.run([sys.executable, str(CLI), str(self.policy),
            '--root', str(self.root), '--policy-sha256', pin or self.pin,
            '--json-out', str(report or self.report)], env=env,
            capture_output=True, text=True, timeout=8)

    def assert_report(self, result, passed):
        self.assertEqual(result.returncode, 0 if passed else 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report, json.loads(self.report.read_text()))
        self.assertIs(report['local_checks_passed'], passed)
        for claim in FALSE_CLAIMS:
            self.assertIs(report[claim], False)
        return report

    def test_success_exit_report_summary(self):
        r = self.assert_report(self.invoke(), True)
        self.assertEqual(r['checked'], 4)
        self.assertTrue(all(x['result'] == 'PASS' for x in r['results']))
        self.assertIn('Result: **PASS**', self.summary.read_text())

    def test_tampered_output_fails(self):
        self.artifact.write_text('{"ok":false,"count":9}')
        r = self.assert_report(self.invoke(), False)
        self.assertEqual([x['result'] for x in r['results']], ['PASS','FAIL','FAIL','FAIL'])
        self.assertIn('Result: **FAIL**', self.summary.read_text())

    def test_wrong_pin_fails(self):
        r = self.assert_report(self.invoke(pin='0'*64), False)
        self.assertEqual(r['errors'], ['POLICY_PIN_MISMATCH'])
        self.assertFalse(r['policy_pin_matched'])
        self.assertEqual(r['checked'], 0)

    def test_tampered_policy_fails(self):
        self.policy.write_bytes(self.policy.read_bytes() + b' ')
        r = self.assert_report(self.invoke(), False)
        self.assertEqual(r['errors'], ['POLICY_PIN_MISMATCH'])

    def test_report_collision_does_not_announce_success(self):
        self.report.write_text('previous report')
        result = self.invoke()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertIn('REPORT_OUTPUT_FAILED', result.stderr)
        self.assertEqual(self.report.read_text(), 'previous report')
        self.assertFalse(self.summary.exists())

    def test_report_symlink_cannot_overwrite(self):
        original = self.artifact.read_bytes()
        self.report.symlink_to(self.artifact)
        result = self.invoke()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertEqual(self.artifact.read_bytes(), original)
        self.assertTrue(self.report.is_symlink())

    def test_missing_report_parent_fails_without_creating_directory(self):
        missing = self.root / 'missing'
        result = self.invoke(report=missing / 'report.json')
        self.assertEqual(result.returncode, 1)
        self.assertFalse(missing.exists())
        self.assertFalse(self.summary.exists())

    def test_duplicate_json_keys_rejected(self):
        self.artifact.write_text('{"ok":false,"ok":true,"count":2}')
        r = self.assert_report(self.invoke(), False)
        self.assertEqual(r['results'][2]['result'], 'FAIL')

    def test_policy_and_artifact_cannot_be_overwritten(self):
        for target in (self.policy, self.artifact):
            with self.subTest(target=target.name):
                original = target.read_bytes()
                result = self.invoke(report=target)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(target.read_bytes(), original)
                self.assertEqual(result.stdout, '')


if __name__ == '__main__':
    unittest.main()
