"""Transient skill archive: exact bytes and offline synthetic invocation only."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"distribution/agensi"))
from build_transient_skill import build, FILES, PIN

class TransientSkillTests(unittest.TestCase):
    def test_reproducibility_and_source_pin(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d,"a.zip"),Path(d,"b.zip")
            self.assertEqual(build(a),build(b))
            self.assertEqual(a.read_bytes(),b.read_bytes())
            with zipfile.ZipFile(a) as z:
                self.assertEqual(sorted(z.namelist()),sorted(FILES))
                for name,path in FILES.items():
                    self.assertEqual(z.read(name),path.read_bytes())
                self.assertEqual(hashlib.sha256(z.read("scripts/check.py")).hexdigest(),PIN)
    def test_transient_execution(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            archive=root/"skill.zip"
            build(archive)
            with zipfile.ZipFile(archive) as z:
                script_bytes=z.read("scripts/check.py")
            policy=root/"policy.json"
            policy.write_text(json.dumps({"schema":"agent-economy.buyer-gate/1","requirements":[{"id":"demo","type":"json_pointer_equals","path":"demo.json","pointer":"/status","expected":"ready"}]}))
            deliverable=root/"demo.json"
            deliverable.write_text('{"status":"ready"}')
            pin=hashlib.sha256(policy.read_bytes()).hexdigest()
            with tempfile.TemporaryDirectory() as temp:
                script=Path(temp,"check.py")
                script.write_bytes(script_bytes)
                self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),PIN)
                env={"PATH":os.environ.get("PATH","/usr/bin:/bin"),"LANG":"C.UTF-8"}
                def run(digest,report):
                    return subprocess.run([sys.executable,"-I",str(script),str(policy),"--policy-sha256",digest,"--root",str(root),"--json-out",str(report)],env=env,capture_output=True,text=True,timeout=10)
                report=root/"pass.json"
                result=run(pin,report)
                self.assertEqual(result.returncode,0,result.stderr+result.stdout)
                data=json.loads(report.read_text())
                self.assertTrue(data["local_checks_passed"])
                for field in ("buyer_identity_verified","buyer_authority_verified","agent_execution_verified","independent_provenance_verified","source_freshness_verified","payment_verified"):
                    self.assertFalse(data[field])
                original=report.read_bytes()
                self.assertNotEqual(run(pin,report).returncode,0)
                self.assertEqual(report.read_bytes(),original)
                wrong=root/"bad-pin.json"
                self.assertNotEqual(run("0"*64,wrong).returncode,0)
                deliverable.write_text('{"status":"wrong"}')
                rejected=root/"rejected.json"
                self.assertNotEqual(run(pin,rejected).returncode,0)
                self.assertFalse(json.loads(rejected.read_text())["local_checks_passed"])
            self.assertFalse(script.exists())
            self.assertTrue(deliverable.exists())
            self.assertTrue(report.exists())

if __name__=="__main__": unittest.main()
