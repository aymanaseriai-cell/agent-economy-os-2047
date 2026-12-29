"""Review-only, fictional Buyer Gate fixtures; narrow MCP stdio subset."""
import hashlib
import json
import sys

VERSION = "2025-06-18"
POLICY_TEXT = "{\n  \"schema\": \"agent-economy.buyer-gate/1\",\n  \"requirements\": [\n    {\n      \"id\": \"report_exists\",\n      \"type\": \"file_exists\",\n      \"path\": \"deliverables/report.json\"\n    },\n    {\n      \"id\": \"status_accepted_by_policy\",\n      \"type\": \"json_pointer_equals\",\n      \"path\": \"deliverables/report.json\",\n      \"pointer\": \"/status\",\n      \"expected\": \"ready_for_review\"\n    },\n    {\n      \"id\": \"required_evidence\",\n      \"type\": \"text_contains\",\n      \"path\": \"deliverables/report.json\",\n      \"needle\": \"reviewer_notes\"\n    }\n  ]\n}\n"
REPORT_TEXT = "{\n  \"status\": \"ready_for_review\",\n  \"reviewer_notes\": \"synthetic example only; not external approval\"\n}\n"
SOURCES = {"policy": {"url": "https://github.com/aymanaseriai-cell/buyer-gate/blob/main/examples/buyer-gate/policy.json", "git_blob": "d1e5bf7206417781ed49af39265d07651869d78d"}, "report": {"url": "https://github.com/aymanaseriai-cell/buyer-gate/blob/main/examples/buyer-gate/deliverables/report.json", "git_blob": "0928cdfbac396c7d9f8c5676065803a6b08ad793"}}
CASES = ("public_example", "missing_report", "wrong_status", "missing_notes")
TOOL = {
    "name": "review_fixture",
    "description": "Evaluate a bundled fictional Buyer Gate example. Local evidence only, no authority or payment.",
    "inputSchema": {"type":"object","properties":{"case_id":{"type":"string","enum":list(CASES)}},"required":["case_id"],"additionalProperties":False},
    "annotations": {"readOnlyHint":True,"destructiveHint":False,"idempotentHint":True,"openWorldHint":False},
}

def verify_fixture(text,sha):
    data=text.encode("utf-8")
    return hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+bytes([0])+data).hexdigest()==sha

def review(case_id):
    if case_id not in CASES:
        raise ValueError("unknown bundled case")
    policy=json.loads(POLICY_TEXT)
    files={"deliverables/report.json":REPORT_TEXT}
    if case_id=="missing_report":
        files={}
    elif case_id=="wrong_status":
        files={"deliverables/report.json":json.dumps({"status":"blocked","reviewer_notes":"fictional negative control"})}
    elif case_id=="missing_notes":
        files={"deliverables/report.json":json.dumps({"status":"ready_for_review"})}
    results=[]
    for req in policy["requirements"]:
        content=files.get(req["path"])
        if req["type"]=="file_exists":
            passed=content is not None
        elif req["type"]=="json_pointer_equals":
            if req["pointer"]!="/status":
                raise ValueError("unsupported fixed pointer")
            passed=content is not None and json.loads(content).get("status")==req["expected"]
        elif req["type"]=="text_contains":
            passed=content is not None and req["needle"] in content
        else:
            raise ValueError("unsupported fixed requirement")
        results.append({"id":req["id"],"passed":passed})
    return {"case_id":case_id,"fictional":True,"review_only":True,"local_policy_pass":all(x["passed"] for x in results),"checks":results,"buyer_identity_verified":False,"buyer_authority_verified":False,"independent_acceptance":False,"purchase_authorized":False,"payment_confirmed":False,"production_verified":False}

def reply(req_id, result=None, error=None):
    return {"jsonrpc":"2.0","id":req_id,**({"error":{"code":error[0],"message":error[1]}} if error else {"result":result})}

class Session:
    def __init__(self):
        self.phase="initial"
    def dispatch(self,msg):
        if not isinstance(msg,dict) or msg.get("jsonrpc")!="2.0" or not isinstance(msg.get("method"),str):
            return reply(None,error=(-32600,"Invalid Request"))
        if "id" not in msg:
            if msg["method"]=="notifications/initialized" and self.phase=="initializing":
                self.phase="ready"
            return None
        i=msg["id"]
        if type(i) not in (str,int):
            return reply(None,error=(-32600,"Invalid request ID"))
        method=msg["method"]
        params=msg.get("params",{})
        if not isinstance(params,dict):
            return reply(i,error=(-32602,"Invalid params"))
        if method=="initialize" and self.phase=="initial":
            if not isinstance(params.get("protocolVersion"),str):
                return reply(i,error=(-32602,"Missing protocolVersion"))
            self.phase="initializing"
            return reply(i,{"protocolVersion":VERSION,"capabilities":{"tools":{}},"serverInfo":{"name":"aeonomy-buyer-gate-review","version":"0.0.1"}})
        if method=="ping":
            return reply(i,{})
        if self.phase!="ready":
            return reply(i,error=(-32000,"Not initialized"))
        if method=="tools/list":
            if params:
                return reply(i,error=(-32602,"No arguments supported"))
            return reply(i,{"tools":[TOOL]})
        if method=="tools/call":
            args=params.get("arguments")
            if set(params)!={"name","arguments"} or params.get("name")!=TOOL["name"] or not isinstance(args,dict) or set(args)!={"case_id"} or type(args["case_id"]) is not str or args["case_id"] not in CASES:
                return reply(i,error=(-32602,"Only the named tool and enumerated fictional case are accepted"))
            result=review(args["case_id"])
            return reply(i,{"content":[{"type":"text","text":json.dumps(result,separators=(",",":"))}],"isError":False})
        return reply(i,error=(-32601,"Method not found"))

def main():
    if not all((verify_fixture(POLICY_TEXT,SOURCES["policy"]["git_blob"]),verify_fixture(REPORT_TEXT,SOURCES["report"]["git_blob"]))):
        raise SystemExit("Bundled fixture hash mismatch")
    session=Session()
    while True:
        line=sys.stdin.buffer.readline(65537)
        if not line: break
        if len(line)>65536:
            raise SystemExit("oversize input")
        try:
            obj=json.loads(line.decode("utf-8"))
        except (ValueError,UnicodeError):
            response=reply(None,error=(-32700,"Parse error"))
        else:
            response=session.dispatch(obj)
        if response is not None:
            print(json.dumps(response,separators=(",",":")),flush=True)

if __name__=="__main__":
    main()

