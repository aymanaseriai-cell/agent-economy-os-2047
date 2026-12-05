import hashlib,json,os,pathlib,resource,subprocess,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).parent.parent/'buyer-gate'))
import check as gate
class ReviewTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=pathlib.Path(self.tmp.name);self.data=self.root/'data';self.data.mkdir()
 def req(self,p='/v',expected=1):return {'id':'value','type':'json_pointer_equals','path':'a.json','pointer':p,'expected':expected}
 def run_cli(self,raw,reqs,expected,cap=None):
  (self.data/'a.json').write_bytes(raw);policy=self.root/'policy.json';b=json.dumps({'schema':gate.SCHEMA,'requirements':reqs}).encode();policy.write_bytes(b)
  def limit():resource.setrlimit(resource.RLIMIT_AS,(cap,cap))
  p=subprocess.run([sys.executable,'-I',gate.__file__,str(policy),'--root',str(self.data),'--policy-sha256',hashlib.sha256(b).hexdigest()],capture_output=True,text=True,timeout=4,preexec_fn=limit if cap else None)
  self.assertEqual(p.returncode,expected,p.stderr);r=json.loads(p.stdout);self.assertEqual(r['local_checks_passed'],expected==0);return r
 def test_large_constrained(self):
  r=self.run_cli(b'['+b'{"a":1},'*500000+b'{"a":1}]',[self.req('/0/a')],1,128*1024*1024);self.assertEqual(r['results'][0]['reason'],'JSON_STRUCTURE_LIMIT_EXCEEDED')
 def test_large_unconstrained(self):
  r=self.run_cli(b'['+b'{"a":1},'*500000+b'{"a":1}]',[self.req('/0/a')],1);self.assertEqual(r['results'][0]['reason'],'JSON_STRUCTURE_LIMIT_EXCEEDED')
 def test_invalid_pointer_before_io(self):
  r=self.run_cli(b'{"v":1}',[{'id':'exists','type':'file_exists','path':'a.json'},self.req('/v~2')],1);self.assertEqual(r['checked'],0);self.assertEqual(r['errors'],['INVALID_JSON_POINTER'])
 def test_slash(self):self.run_cli(b'{"a/b":1}',[self.req('/a~1b')],0)
 def test_tilde(self):self.run_cli(b'{"a~b":1}',[self.req('/a~0b')],0)
 def test_bad_index(self):self.run_cli(b'{"v":[1,2]}',[self.req('/v/01',2)],1)
 def test_bool(self):self.run_cli(b'{"v":true}',[self.req()],1)
 def test_duplicates(self):self.run_cli(b'{"v":{"a":1,"a":1}}',[self.req('/v/a')],1)
 def test_string_punctuation(self):
  v='[]{}:,\\"'*30000; self.assertEqual(gate.strict_json(json.dumps(v)),v)
 def test_limit_boundary(self):
  # array of n zeroes counts n+1 delimiters
  n=gate.MAX_JSON_STRUCTURAL_TOKENS-1; self.assertEqual(len(gate.strict_json('['+','.join(['0']*n)+']')),n)
  with self.assertRaisesRegex(gate.GateError,'JSON_STRUCTURE_LIMIT_EXCEEDED'):gate.strict_json('['+','.join(['0']*(n+1))+']')
 def test_memory_exception_cache(self):
  views=gate._ArtifactViews(b'{}')
  with patch.object(gate,'strict_json',side_effect=MemoryError) as p:
   for _ in range(2):
    with self.assertRaisesRegex(gate.GateError,'JSON_RESOURCE_EXHAUSTED'):views.json()
   self.assertEqual(p.call_count,1)
  self.assertEqual(views.digest(),hashlib.sha256(b'{}').hexdigest())
if __name__=='__main__':unittest.main(verbosity=2)
