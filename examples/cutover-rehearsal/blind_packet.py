#!/usr/bin/env python3
"""Create a blinded, synthetic-only evaluation packet; never upload anything."""
import argparse
import hashlib
from pathlib import Path
import random
import runpy

FIXTURES = runpy.run_path(str(Path(__file__).resolve().with_name("run.py")))


def export_packet(destination):
    # Never overwrite an existing directory or use a shared writable location.
    destination = Path(destination)
    destination.mkdir(mode=0o700, exist_ok=False)
    packet = destination / "partner-packet"
    private = destination / "facilitator-only"
    packet.mkdir(mode=0o700)
    private.mkdir(mode=0o700)
    encode = FIXTURES["encode"]
    policy_bytes = encode(FIXTURES["policy"]())
    (private / "policy.json").write_bytes(policy_bytes)
    cases = FIXTURES["synthetic_cases"]()
    random.SystemRandom().shuffle(cases)
    key = []
    for i, (name, evidence, _, expected) in enumerate(cases, 1):
        case_id = f"case-{i:02d}"
        payload = encode(evidence)
        (packet / f"{case_id}.json").write_bytes(payload)
        key.append({"case_id": case_id, "fixture": name, "expected_accept": expected,
                    "sha256": hashlib.sha256(payload).hexdigest()})
    criteria = {
        "synthetic_only": True,
        "source_version": "old-1", "target_version": "new-2",
        "target_environment": "synthetic_staging", "rollback_rehearsed": True,
        "expected_events": FIXTURES["EXPECTED"], "event_count": 3,
        "rule": "Exactly the three expected ordered events; no additional or missing events. "
                "The fixed fixture also requires canonical JSON bytes.",
    }
    criteria_bytes = encode(criteria)
    (packet / "criteria.json").write_bytes(criteria_bytes)
    (packet / "decisions.blank.json").write_bytes(encode({
        "preparation_seconds": None, "review_seconds": None,
        "decisions": [{"case_id": row["case_id"], "accept": None} for row in key],
    }))
    (private / "answer-key.json").write_bytes(encode({
        "synthetic_only": True, "policy_sha256": hashlib.sha256(policy_bytes).hexdigest(),
        "criteria_sha256": hashlib.sha256(criteria_bytes).hexdigest(),
        "cases": key,
    }))
    return packet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new directory in a trusted local parent")
    args = parser.parse_args()
    export_packet(args.destination)
    print("Synthetic packet created. Share partner-packet only, never facilitator-only.")


if __name__ == "__main__":
    main()
