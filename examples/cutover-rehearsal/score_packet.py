#!/usr/bin/env python3
"""Score two complete synthetic decision sheets locally; no commercial claims."""
import argparse
import hashlib
import json
from pathlib import Path

IDS = {f"case-{i:02d}" for i in range(1, 10)}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def index(rows, field):
    result = {}
    for row in rows:
        case = row["case_id"]
        value = row[field]
        if case not in IDS or case in result or type(value) is not bool:
            raise ValueError("invalid or duplicate case decision")
        result[case] = value
    if set(result) != IDS:
        raise ValueError("incomplete case set")
    return result


def score(expected, sheet):
    observed = index(sheet["decisions"], "accept")
    times = [sheet[name] for name in ("preparation_seconds", "review_seconds")]
    if any(type(v) is not int or v < 0 or v > 86400 for v in times):
        raise ValueError("record nonnegative integer seconds for both time fields")
    return {
        "false_accepts": sum(observed[k] and not expected[k] for k in IDS),
        "false_rejects": sum(not observed[k] and expected[k] for k in IDS),
        "preparation_seconds": times[0],
        "review_seconds": times[1],
        "total_seconds": sum(times),
    }


def compare(packet_root, baseline, gate):
    root = Path(packet_root)
    key = read_json(root / "facilitator-only/answer-key.json")
    if key.get("synthetic_only") is not True:
        raise ValueError("synthetic packet required")
    expected = index(key["cases"], "expected_accept")
    if sum(expected.values()) != 1:
        raise ValueError("unexpected fixture distribution")
    for row in key["cases"]:
        payload = (root / "partner-packet" / (row["case_id"] + ".json")).read_bytes()
        if hashlib.sha256(payload).hexdigest() != row["sha256"]:
            raise ValueError("fixture bytes changed")
    criteria = (root / "partner-packet/criteria.json").read_bytes()
    if hashlib.sha256(criteria).hexdigest() != key.get("criteria_sha256"):
        raise ValueError("criteria bytes changed or digest missing")
    policy = (root / "facilitator-only/policy.json").read_bytes()
    if hashlib.sha256(policy).hexdigest() != key["policy_sha256"]:
        raise ValueError("policy bytes changed")
    a, b = score(expected, baseline), score(expected, gate)
    fewer_unsafe = b["false_accepts"] < a["false_accepts"]
    no_extra_rejects = b["false_rejects"] <= a["false_rejects"]
    equal_errors = (b["false_accepts"], b["false_rejects"]) == (a["false_accepts"], a["false_rejects"])
    seconds_saved = a["total_seconds"] - b["total_seconds"]
    return {
        "synthetic_only": True, "existing": a, "buyer_gate": b,
        "seconds_saved_including_setup": seconds_saved,
        "pilot_signal": (fewer_unsafe and no_extra_rejects) or (equal_errors and seconds_saved > 0),
        "timings_and_decisions_self_reported": True,
        "customer_savings_verified": False, "revenue_verified": False,
        "release_authorized": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet_root", type=Path)
    parser.add_argument("baseline_sheet", type=Path)
    parser.add_argument("gate_sheet", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.packet_root, read_json(args.baseline_sheet),
                             read_json(args.gate_sheet)), indent=2))


if __name__ == "__main__":
    main()
