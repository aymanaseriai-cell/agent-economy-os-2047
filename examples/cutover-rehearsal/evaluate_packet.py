#!/usr/bin/env python3
"""Generate a synthetic Buyer Gate decision sheet without reading the answer key."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

CHECKER = Path(__file__).resolve().parents[2] / "buyer-gate/check.py"


def evaluate(packet, policy, pin, preparation_seconds):
    if type(preparation_seconds) is not int or not 0 <= preparation_seconds <= 86400:
        raise ValueError("record actual preparation seconds")
    started = time.monotonic()
    policy_bytes = Path(policy).read_bytes()
    if hashlib.sha256(policy_bytes).hexdigest() != pin:
        raise ValueError("independently supplied policy pin does not match")
    decisions = []
    with tempfile.TemporaryDirectory(prefix="gate-packet-") as temp:
        root = Path(temp)
        pinned = root / "policy.json"
        pinned.write_bytes(policy_bytes)
        for i in range(1, 10):
            case_id = f"case-{i:02d}"
            source = Path(packet) / (case_id + ".json")
            if source.is_symlink() or not source.is_file():
                raise ValueError("missing or invalid synthetic fixture")
            case = root / case_id
            case.mkdir(mode=0o700)
            (case / "evidence.json").write_bytes(source.read_bytes())
            run = subprocess.run(
                [sys.executable, "-I", str(CHECKER), str(pinned),
                 "--root", str(case), "--policy-sha256", pin],
                capture_output=True, timeout=20,
                env={"PATH": os.defpath, "LANG": "C.UTF-8"},
            )
            report = json.loads(run.stdout)
            passed = report.get("local_checks_passed")
            if (type(passed) is not bool or report.get("policy_pin_matched") is not True
                    or report.get("errors") or not report.get("checked")
                    or run.returncode != (0 if passed else 1)):
                raise RuntimeError("invalid checker result: " + case_id)
            decisions.append({"case_id": case_id, "accept": passed})
    return {"preparation_seconds": preparation_seconds,
            "review_seconds": math.ceil(time.monotonic() - started),
            "decisions": decisions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("partner_packet", type=Path)
    parser.add_argument("buyer_policy", type=Path)
    parser.add_argument("--policy-sha256", required=True)
    parser.add_argument("--preparation-seconds", required=True, type=int)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.partner_packet, args.buyer_policy,
                              args.policy_sha256, args.preparation_seconds), indent=2))


if __name__ == "__main__":
    main()
