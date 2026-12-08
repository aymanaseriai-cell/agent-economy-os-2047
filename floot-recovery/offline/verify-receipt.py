#!/usr/bin/env python3
"""Verify a Floot synthetic example receipt against the pinned GitHub fixtures."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "356d26d03b07c1c8c58eab92e0322624a248d823"
POLICY = "ae7d7d0a4f151cd4e6751b035e945ea0559917aa5afa08413dad1fc3bc992b38"
MATRIX_PINS = {"pass":"69062fda06044aef70815f4f07a2db669cef44bccd3947832ca59280d35b6415","fail":"d6e756a371eec71e9716443ce05f2618604185b09432120f72061e78e753cbeb"}
LIMIT = 8192

def read(path):
    with path.open("rb") as f:
        data = f.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("file exceeds the synthetic demo size limit")
    return data

def unique(items):
    result = {}
    for k, v in items:
        if k in result:
            raise ValueError("duplicate JSON field")
        result[k] = v
    return result

def decode(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def verify(path):
    receipt = decode(read(path))
    if not isinstance(receipt, dict) or not isinstance(receipt.get("result"), dict):
        raise ValueError("unexpected receipt")
    example = receipt["result"].get("fixture")
    if example not in ("pass", "fail"):
        raise ValueError("only the bundled pass/fail examples are covered")
    current = ROOT / "examples" / "matrix-demo"
    policy = read(current / "policy.json")
    if sha(policy) != POLICY:
        raise ValueError("local policy digest does not match the pinned example")
    matrix = read(current / example / "matrix.json")
    if sha(matrix) != MATRIX_PINS[example]:
        raise ValueError("local matrix digest does not match the pinned example")
    cases = decode(matrix)["cases"]
    checks = [
        {"id": a["id"], "observed": cases[a["id"]], "passed": cases[a["id"]] == a["expected"]}
        for a in decode(policy)["requirements"]
    ]
    expected = {
        "schema": "agent-economy.recovery-receipt/1",
        "sourceCommit": SOURCE,
        "result": {
            "scope": "bundled-synthetic-only", "fixture": example,
            "passed": all(c["passed"] for c in checks),
            "policySha256": POLICY, "artifactSha256": sha(matrix), "checks": checks,
            "executionVerified": False, "provenanceVerified": False,
            "buyerIdentityVerified": False, "freshnessVerified": False, "paymentVerified": False,
        },
    }
    if json.dumps(receipt, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError("receipt does not match the independently computed reference")
    return expected["result"]["passed"]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    try:
        status = verify(args.receipt)
    except (OSError, UnicodeError, ValueError, KeyError, TypeError, RecursionError) as exc:
        print("REJECTED: " + str(exc))
        return 1
    print("MATCH: expected synthetic " + ("PASS" if status else "FAIL"))
    print("Not a signature, proof of execution, or customer acceptance.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
