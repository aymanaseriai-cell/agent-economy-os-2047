"""Regression tests for bounded, single-file derived views."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'buyer-gate'))
import check as gate

@unittest.skipUnless(gate.DIR_FD_SUPPORTED, 'secure POSIX traversal required')
class CachedViewsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.policy = self.root / 'policy.json'
        self.raw = b'{"value":1,"other":2}'
        (self.root / 'a.json').write_bytes(self.raw)

    def run_gate(self, reqs):
        raw = json.dumps({'schema':gate.SCHEMA,'requirements':reqs}).encode()
        self.policy.write_bytes(raw)
        return gate.check(self.policy, self.root, hashlib.sha256(raw).hexdigest())

    def req(self, i, kind, path='a.json', **kwargs):
        return dict(id=f'item_{i}', type=kind, path=path, **kwargs)

    def pointer(self, i, pointer='/value', expected=1, path='a.json'):
        return self.req(i,'json_pointer_equals',path,pointer=pointer,expected=expected)

    def digest(self, i, raw=None):
        return self.req(i,'file_sha256',expected_sha256=hashlib.sha256(self.raw if raw is None else raw).hexdigest())

    def test_thirty_json_predicates_parse_once(self):
        with patch.object(gate,'strict_json',wraps=gate.strict_json) as parser:
            result = self.run_gate([self.pointer(i) for i in range(30)])
        self.assertTrue(result['local_checks_passed'])
        self.assertEqual(parser.call_count,2)  # policy + artifact

    def test_repeated_digests_hash_once(self):
        with patch.object(gate,'sha',wraps=gate.sha) as sha:
            result = self.run_gate([self.digest(i) for i in range(30)])
        self.assertTrue(result['local_checks_passed'])
        self.assertEqual(sha.call_count,2)  # policy + artifact

    def test_invalid_json_cached_without_poisoning_text_or_digest(self):
        raw = b'not valid JSON'
        (self.root/'a.json').write_bytes(raw)
        with patch.object(gate,'strict_json',wraps=gate.strict_json) as parser:
            result = self.run_gate([self.pointer(0),self.req(1,'text_contains',needle='valid'),self.pointer(2),self.digest(3,raw)])
        self.assertEqual([r['result'] for r in result['results']],['FAIL','PASS','FAIL','PASS'])
        self.assertEqual([result['results'][i]['reason'] for i in (0,2)],['INVALID_ARTIFACT_CONTENT']*2)
        self.assertEqual(parser.call_count,2)

    def test_invalid_utf8_does_not_poison_hash(self):
        raw = b'\xff\xfe'
        (self.root/'a.json').write_bytes(raw)
        result = self.run_gate([self.req(0,'text_contains',needle='x'),self.digest(1,raw),self.pointer(2)])
        self.assertEqual([r['result'] for r in result['results']],['FAIL','PASS','FAIL'])
        self.assertEqual([result['results'][i]['reason'] for i in (0,2)],['INVALID_ARTIFACT_CONTENT']*2)

    def test_distinct_paths_and_pointer_errors_are_independent(self):
        (self.root/'b.json').write_bytes(b'{"value":9}')
        with patch.object(gate,'strict_json',wraps=gate.strict_json) as parser:
            result = self.run_gate([self.pointer(0,'/missing'),self.pointer(1,expected=9,path='b.json'),self.pointer(2)])
        self.assertEqual([r['result'] for r in result['results']],['FAIL','PASS','PASS'])
        self.assertEqual(result['results'][0]['reason'],'POINTER_NOT_FOUND')
        self.assertEqual(parser.call_count,3)

    def test_no_json_parse_for_hash_or_text_only(self):
        with patch.object(gate,'strict_json',wraps=gate.strict_json) as parser:
            result = self.run_gate([self.digest(0),self.req(1,'text_contains',needle='value')])
        self.assertTrue(result['local_checks_passed'])
        self.assertEqual(parser.call_count,1)

    def test_text_and_json_decode_once(self):
        class CountBytes(bytes):
            calls=0
            def decode(self,*a,**kw):
                type(self).calls+=1
                return super().decode(*a,**kw)
        real=gate._read_artifact_fd
        with patch.object(gate,'_read_artifact_fd',side_effect=lambda fd:CountBytes(real(fd))):
            result=self.run_gate([self.req(0,'text_contains',needle='value'),self.pointer(1),self.pointer(2),self.req(3,'text_contains',needle='other')])
        self.assertTrue(result['local_checks_passed'])
        self.assertEqual(CountBytes.calls,1)

if __name__=='__main__':
    unittest.main()
