"""Local, synthetic regressions for single-path evidence consistency."""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'buyer-gate'))
import check as gate


@unittest.skipUnless(gate.DIR_FD_SUPPORTED, 'secure POSIX traversal required')
class SnapshotTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / 'answer.txt'
        self.file.write_bytes(b'alpha')
        self.policy = self.root / 'policy.json'

    def run_gate(self, reqs):
        raw = json.dumps({'schema': gate.SCHEMA, 'requirements': reqs}).encode()
        self.policy.write_bytes(raw)
        return gate.check(self.policy, self.root, hashlib.sha256(raw).hexdigest())

    def digest(self, rid, data, path='answer.txt'):
        return {'id': rid, 'type': 'file_sha256', 'path': path,
                'expected_sha256': hashlib.sha256(data).hexdigest()}

    def exists(self, rid, path='answer.txt'):
        return {'id': rid, 'type': 'file_exists', 'path': path}

    def test_incompatible_digests_cannot_both_pass_after_swap(self):
        original = gate._read_artifact_fd
        def swap(fd):
            data = original(fd)
            self.file.write_bytes(b'bravo')
            return data
        with patch.object(gate, '_read_artifact_fd', side_effect=swap) as reader:
            result = self.run_gate([self.digest('first', b'alpha'), self.digest('second', b'bravo')])
        self.assertFalse(result['local_checks_passed'])
        self.assertEqual([r['result'] for r in result['results']], ['PASS', 'FAIL'])
        self.assertEqual(reader.call_count, 1)

    def test_same_path_mixed_predicates_open_once(self):
        with patch.object(gate, '_open_artifact_beneath', wraps=gate._open_artifact_beneath) as op:
            result = self.run_gate([self.exists('present'), self.digest('digest', b'alpha'),
                {'id':'needle','type':'text_contains','path':'answer.txt','needle':'alpha'}])
        self.assertTrue(result['local_checks_passed'])
        self.assertEqual(op.call_count, 1)

    def test_interleaved_paths_preserve_report_order(self):
        (self.root / 'other.txt').write_bytes(b'other')
        result = self.run_gate([self.digest('first', b'alpha'), self.digest('middle', b'other', 'other.txt'), self.exists('last')])
        self.assertTrue(result['local_checks_passed'])
        self.assertEqual([r['id'] for r in result['results']], ['first', 'middle', 'last'])

    def test_existence_only_does_not_read_bytes(self):
        with patch.object(gate, '_read_artifact_fd', side_effect=AssertionError('unneeded read')):
            result = self.run_gate([self.exists('present'), self.exists('again')])
        self.assertTrue(result['local_checks_passed'])

    def test_read_failure_fails_all_predicates_for_path(self):
        with patch.object(gate, '_read_artifact_fd', side_effect=self.close_and_fail):
            result = self.run_gate([self.exists('present'), self.digest('digest', b'alpha')])
        self.assertFalse(result['local_checks_passed'])
        self.assertEqual([r['reason'] for r in result['results']], ['ARTIFACT_CHANGED_DURING_READ']*2)

    @staticmethod
    def close_and_fail(fd):
        os.close(fd)
        raise gate.GateError('ARTIFACT_CHANGED_DURING_READ')

    def test_detect_size_change_during_read(self):
        fd = gate._open_regular_artifact(self.file)
        real = os.fstat
        count = 0
        def mutate(n):
            nonlocal count
            count += 1
            if count == 2:
                self.file.write_bytes(b'longer content')
            return real(n)
        with patch.object(gate.os, 'fstat', side_effect=mutate):
            with self.assertRaisesRegex(gate.GateError, 'ARTIFACT_CHANGED_DURING_READ'):
                gate._read_artifact_fd(fd)
        with self.assertRaises(OSError):
            real(fd)

    def test_detect_same_size_timestamp_change(self):
        fd = gate._open_regular_artifact(self.file)
        real = os.fstat
        count = 0
        def mutate(n):
            nonlocal count
            count += 1
            if count == 2:
                prior = real(n)
                self.file.write_bytes(b'bravo')
                os.utime(self.file, ns=(prior.st_atime_ns, prior.st_mtime_ns + 1000000000))
            return real(n)
        with patch.object(gate.os, 'fstat', side_effect=mutate):
            with self.assertRaisesRegex(gate.GateError, 'ARTIFACT_CHANGED_DURING_READ'):
                gate._read_artifact_fd(fd)

    def test_empty_stable_file(self):
        self.file.write_bytes(b'')
        self.assertTrue(self.run_gate([self.digest('empty', b'')])['local_checks_passed'])

    def test_invalid_json_does_not_invalidate_valid_digest(self):
        result = self.run_gate([self.digest('digest', b'alpha'),
            {'id':'json_check','type':'json_pointer_equals','path':'answer.txt','pointer':'/value','expected':1}])
        self.assertEqual([r['result'] for r in result['results']], ['PASS','FAIL'])
        self.assertFalse(result['local_checks_passed'])


if __name__ == '__main__':
    unittest.main()
