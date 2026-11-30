"""Synthetic tests for strict single-link input policy; no live data."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'buyer-gate'))
import check as gate

@unittest.skipUnless(gate.DIR_FD_SUPPORTED, 'POSIX traversal required')
class HardLinkTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / 'root'; self.root.mkdir()
        self.artifact = self.root / 'output.txt'; self.artifact.write_bytes(b'alpha')
        self.alias = self.base / 'alias.txt'
        self.policy = self.base / 'policy.json'
        raw = json.dumps({'schema':gate.SCHEMA,'requirements':[
            {'id':'present','type':'file_exists','path':'output.txt'},
            {'id':'digest','type':'file_sha256','path':'output.txt','expected_sha256':hashlib.sha256(b'alpha').hexdigest()}]}).encode()
        self.policy.write_bytes(raw); self.pin = hashlib.sha256(raw).hexdigest()
    def check(self):
        return gate.check(self.policy,self.root,self.pin)
    def test_normal_artifact_passes(self):
        self.assertTrue(self.check()['local_checks_passed'])
    def test_outside_alias_rejected(self):
        self.artifact.rename(self.alias); os.link(self.alias,self.artifact)
        r=self.check(); self.assertFalse(r['local_checks_passed'])
        self.assertEqual([x['reason'] for x in r['results']],['HARDLINK_ARTIFACT_NOT_ALLOWED']*2)
    def test_inside_alias_rejected(self):
        os.link(self.artifact,self.root/'other.txt')
        self.assertFalse(self.check()['local_checks_passed'])
    def test_policy_alias_rejected(self):
        os.link(self.policy,self.alias)
        r=self.check(); self.assertFalse(r['local_checks_passed'])
        self.assertEqual(r['errors'],['HARDLINK_POLICY_NOT_ALLOWED'])
    def test_direct_reader_rejects_alias(self):
        os.link(self.artifact,self.alias)
        with self.assertRaisesRegex(gate.GateError,'HARDLINK_ARTIFACT_NOT_ALLOWED'):
            gate.byte_artifact(self.artifact)
    def test_alias_added_after_open_before_read(self):
        fd=gate._open_regular_artifact(self.artifact); os.link(self.artifact,self.alias)
        with self.assertRaisesRegex(gate.GateError,'HARDLINK_ARTIFACT_NOT_ALLOWED'):
            gate._read_artifact_fd(fd)
        with self.assertRaises(OSError): os.fstat(fd)
    def test_alias_added_during_read(self):
        fd=gate._open_regular_artifact(self.artifact); real=os.fstat; calls=0
        def mutate(n):
            nonlocal calls
            calls+=1
            if calls==2: os.link(self.artifact,self.alias)
            return real(n)
        with patch.object(gate.os,'fstat',side_effect=mutate):
            with self.assertRaisesRegex(gate.GateError,'HARDLINK_ARTIFACT_NOT_ALLOWED'):
                gate._read_artifact_fd(fd)
        with self.assertRaises(OSError): real(fd)
    def test_unlinked_descriptor_rejected(self):
        fd=gate._open_regular_artifact(self.artifact); self.artifact.unlink()
        with self.assertRaisesRegex(gate.GateError,'HARDLINK_ARTIFACT_NOT_ALLOWED'):
            gate._read_artifact_fd(fd)
    def test_policy_added_alias_during_read(self):
        real=os.fstat; calls=0
        def mutate(n):
            nonlocal calls
            calls+=1
            if calls==2: os.link(self.policy,self.alias)
            return real(n)
        with patch.object(gate.os,'fstat',side_effect=mutate):
            with self.assertRaisesRegex(gate.GateError,'HARDLINK_POLICY_NOT_ALLOWED'):
                gate._read_policy_bytes(self.policy)
