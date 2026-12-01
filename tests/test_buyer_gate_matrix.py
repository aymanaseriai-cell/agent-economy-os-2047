"""Synthetic compatibility evidence checks; no real execution attestation."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'buyer-gate'))
from check import SCHEMA, check


class MatrixEvidenceTests(unittest.TestCase):
    def test_required_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            policy = root / 'policy.json'
            artifact = root / 'matrix.json'
            policy.write_text(json.dumps({'schema': SCHEMA, 'requirements': [
                {'id': case, 'type': 'json_pointer_equals', 'path': 'matrix.json',
                 'pointer': '/cases/' + case, 'expected': 'passed'}
                for case in ('edit', 'reconstruct', 'repair')]}))
            pin = hashlib.sha256(policy.read_bytes()).hexdigest()
            good = {'edit': 'passed', 'reconstruct': 'passed', 'repair': 'passed'}
            for status in ('passed', 'failed', 'skipped', 'unsupported', 'auth_required', None):
                with self.subTest(status=status):
                    cases = dict(good)
                    if status is None:
                        del cases['repair']
                    else:
                        cases['repair'] = status
                    artifact.write_text(json.dumps({'cases': cases}))
                    result = check(policy, root, pin)
                    self.assertEqual(result['local_checks_passed'], status == 'passed')
                    self.assertFalse(result['agent_execution_verified'])
                    self.assertFalse(result['source_freshness_verified'])


if __name__ == '__main__':
    unittest.main()
