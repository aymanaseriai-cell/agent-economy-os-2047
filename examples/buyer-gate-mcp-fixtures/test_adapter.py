import json, subprocess, sys, unittest
from pathlib import Path
import adapter
SCRIPT=Path(__file__).with_name("adapter.py")
def request(i,m,params=None):
    return {"jsonrpc":"2.0","id":i,"method":m,"params":params or {}}
def call(i,case,extra=None):
    return request(i,"tools/call",{"name":"review_fixture","arguments":{"case_id":case,**(extra or {})}})
def transact(*messages):
    rows=[json.dumps(m) for m in messages]
    p=subprocess.run([sys.executable,"-B",str(SCRIPT)],input="\n".join(rows)+"\n",text=True,capture_output=True,timeout=5,check=True)
    return [json.loads(r) for r in p.stdout.splitlines()]
init=request(1,"initialize",{"protocolVersion":adapter.VERSION,"capabilities":{},"clientInfo":{"name":"local-test","version":"0.0.1"}})
notification={"jsonrpc":"2.0","method":"notifications/initialized"}
class ReviewTests(unittest.TestCase):
    def test_source_blobs(self):
        self.assertTrue(adapter.verify_fixture(adapter.POLICY_TEXT,adapter.SOURCES["policy"]["git_blob"]))
        self.assertTrue(adapter.verify_fixture(adapter.REPORT_TEXT,adapter.SOURCES["report"]["git_blob"]))
    def test_stdio_lifecycle(self):
        result=transact(init,notification,request(2,"tools/list"),call(3,"public_example"))
        self.assertEqual([1,2,3],[r["id"] for r in result])
        self.assertEqual(adapter.VERSION,result[0]["result"]["protocolVersion"])
        self.assertEqual(["review_fixture"],[t["name"] for t in result[1]["result"]["tools"]])
        self.assertTrue(json.loads(result[2]["result"]["content"][0]["text"])["local_policy_pass"])
    def test_missing_report(self):
        self.assertFalse(adapter.review("missing_report")["local_policy_pass"])
    def test_wrong_status(self):
        self.assertFalse(adapter.review("wrong_status")["local_policy_pass"])
    def test_missing_notes(self):
        self.assertFalse(adapter.review("missing_notes")["local_policy_pass"])
    def test_authority_never_implied(self):
        for case in adapter.CASES:
            result=adapter.review(case)
            for key in ("buyer_identity_verified","buyer_authority_verified","independent_acceptance","purchase_authorized","payment_confirmed","production_verified"):
                self.assertIs(result[key],False)
    def test_no_arbitrary_case(self):
        result=transact(init,notification,call(3,"../unknown"))
        self.assertEqual(-32602,result[-1]["error"]["code"])
    def test_no_extra_args(self):
        result=transact(init,notification,call(3,"public_example",{"path":"outside"}))
        self.assertEqual(-32602,result[-1]["error"]["code"])
    def test_before_init(self):
        self.assertEqual(-32000,transact(request(2,"tools/list"))[0]["error"]["code"])
    def test_unknown_tool(self):
        result=transact(init,notification,request(3,"tools/call",{"name":"unknown","arguments":{}}))
        self.assertEqual(-32602,result[-1]["error"]["code"])
    def test_no_resources_or_commands(self):
        result=transact(init,notification,request(3,"resources/read",{"uri":"file:///unknown"}))
        self.assertEqual(-32601,result[-1]["error"]["code"])
    def test_deterministic(self):
        self.assertEqual(adapter.review("public_example"),adapter.review("public_example"))
if __name__=="__main__": unittest.main()

