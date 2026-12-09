"""Synthetic compute handoff: what the existing offline Buyer Gate can and cannot prove."""
from pathlib import Path
import hashlib, json, subprocess, sys, tempfile

CHECK = Path(__file__).resolve().parents[1] / "buyer-gate" / "check.py"
EXPECTED_BYTES = b"synthetic computation result: fixed fixture\n"
BASE = {"job_id": "demo-job-24", "attempt": 2, "scope": "aggregate-fake-rows", "status": "SUCCEEDED"}

def run():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        def put(name, obj):
            (root / name).write_text(json.dumps(obj, sort_keys=True), encoding="utf-8")
        rules = [
            {"id":k, "type":"json_pointer_equals", "path":"receipt.json", "pointer":"/"+k, "expected":v}
            for k, v in BASE.items()
        ]
        rules.append({"id":"artifact_digest", "type":"file_sha256", "path":"result.bin",
                      "expected_sha256":hashlib.sha256(EXPECTED_BYTES).hexdigest()})
        put("policy.json", {"schema":"agent-economy.buyer-gate/1", "requirements":rules})
        pin = hashlib.sha256((root / "policy.json").read_bytes()).hexdigest()

        def check(label, receipt, result, expected_pass, expected_failure=None):
            put("receipt.json", receipt)
            artifact = root / "result.bin"
            artifact.unlink(missing_ok=True)
            if result is not None:
                artifact.write_bytes(result)
            out = root / (label + ".json")
            p = subprocess.run(
                [sys.executable,str(CHECK),str(root / "policy.json"),"--policy-sha256",pin,
                 "--root",str(root),"--json-out",str(out)],
                env={},capture_output=True,text=True,timeout=10)
            assert p.returncode == (0 if expected_pass else 1), p.stderr
            r = json.loads(out.read_text())
            assert r["local_checks_passed"] is expected_pass
            assert not any(r[key] for key in ("agent_execution_verified", "source_freshness_verified",
                                              "independent_provenance_verified", "payment_verified"))
            if expected_failure:
                assert any(x["id"] == expected_failure and x["result"] != "PASS" for x in r["results"])
            print(label, "LOCAL PASS" if expected_pass else "HOLD")

        check("match", BASE, EXPECTED_BYTES, True)
        check("missing_output", BASE, None, False, "artifact_digest")
        check("wrong_scope", dict(BASE,scope="other-job"), EXPECTED_BYTES, False, "scope")
        check("old_attempt", dict(BASE,attempt=1), EXPECTED_BYTES, False, "attempt")
        check("changed_output", BASE, b"different", False, "artifact_digest")
        # Separate invocation with identical evidence is accepted by this stateless checker.
        check("identical_replay", BASE, EXPECTED_BYTES, True)
    print("6/6 expected outcomes; exact replay is not blocked by this CLI alone.")

if __name__ == "__main__":
    run()
