"""Descriptor-relative artifact traversal regressions; synthetic local data only."""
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


@unittest.skipUnless(gate.DIR_FD_SUPPORTED, 'secure POSIX descriptor traversal required')
class DirectoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / 'root'
        self.outside = self.base / 'outside'
        (self.root / 'nested' / 'deep').mkdir(parents=True)
        (self.outside / 'deep').mkdir(parents=True)
        (self.root / 'nested' / 'deep' / 'result.txt').write_bytes(b'inside')
        (self.outside / 'deep' / 'result.txt').write_bytes(b'outside')
        self.policy = self.base / 'policy.json'

    def run_gate(self, requirements=None):
        if requirements is None:
            requirements = [{'id':'digest', 'type':'file_sha256', 'path':'nested/deep/result.txt',
                             'expected_sha256':hashlib.sha256(b'inside').hexdigest()}]
        raw = json.dumps({'schema':gate.SCHEMA, 'requirements':requirements}).encode()
        self.policy.write_bytes(raw)
        return gate.check(self.policy, self.root, hashlib.sha256(raw).hexdigest())

    def swap(self):
        (self.root / 'nested').rename(self.root / 'old')
        (self.root / 'nested').symlink_to(self.outside, target_is_directory=True)

    def test_nested_positive(self):
        self.assertTrue(self.run_gate()['local_checks_passed'])

    def test_static_intermediate_symlink_rejected(self):
        self.swap()
        self.assertFalse(self.run_gate()['local_checks_passed'])

    def test_swap_after_preflight_rejects_outside_digest(self):
        orig = gate.protected_file
        def replace(root, relative):
            result = orig(root, relative)
            self.swap()
            return result
        requirements = [{'id':'digest', 'type':'file_sha256', 'path':'nested/deep/result.txt',
                         'expected_sha256':hashlib.sha256(b'outside').hexdigest()}]
        with patch.object(gate, 'protected_file', side_effect=replace):
            self.assertFalse(self.run_gate(requirements)['local_checks_passed'])

    def test_swap_after_preflight_rejects_file_exists(self):
        orig = gate.protected_file
        def replace(root, relative):
            result = orig(root, relative)
            self.swap()
            return result
        with patch.object(gate, 'protected_file', side_effect=replace):
            self.assertFalse(self.run_gate([{'id':'exists','type':'file_exists','path':'nested/deep/result.txt'}])['local_checks_passed'])

    def test_swap_after_open_pins_original_directory(self):
        real_open = os.open
        def replace(path, flags, **kwargs):
            fd = real_open(path, flags, **kwargs)
            if path == 'nested':
                self.swap()
            return fd
        with patch.object(gate.os, 'open', side_effect=replace):
            self.assertTrue(self.run_gate()['local_checks_passed'])

    def test_missing_nested_file_fails(self):
        (self.root / 'nested' / 'deep' / 'result.txt').unlink()
        self.assertFalse(self.run_gate()['local_checks_passed'])

    def test_unsupported_platform_fails_closed(self):
        with patch.object(gate, 'DIR_FD_SUPPORTED', False):
            self.assertEqual(self.run_gate()['errors'], ['SECURE_PATH_TRAVERSAL_UNSUPPORTED'])

    def test_lexical_traversal_rejected(self):
        self.assertFalse(self.run_gate([{'id':'exists','type':'file_exists','path':'nested/../result.txt'}])['local_checks_passed'])

    def test_descriptor_count_stable_on_success_and_error(self):
        if not Path('/proc/self/fd').is_dir():
            self.skipTest('Linux descriptor inventory required')
        before = len(list(Path('/proc/self/fd').iterdir()))
        for _ in range(20):
            self.assertTrue(self.run_gate()['local_checks_passed'])
        (self.root / 'nested' / 'deep' / 'result.txt').unlink()
        for _ in range(20):
            self.assertFalse(self.run_gate()['local_checks_passed'])
        self.assertEqual(len(list(Path('/proc/self/fd').iterdir())), before)


if __name__ == '__main__':
    unittest.main()
