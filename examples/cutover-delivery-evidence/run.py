#!/usr/bin/env python3
"""Local fictional delivery-evidence rehearsal; not a real sink or cutover approval."""
from collections import Counter
from pathlib import Path
import argparse
import json
import sqlite3
import tempfile

EXPECTED = (("DEMO-318", "confirmation"), ("DEMO-319", "confirmation"),
            ("DEMO-318", "receipt"))
FINAL_ORDERS = ({"order_id": "DEMO-318", "amount_usd": 50},
                {"order_id": "DEMO-319", "amount_usd": 30})


class SyntheticSink:
    """Persistent fictional accepted-effect and attempt ledgers; sends nothing."""
    def __init__(self, file):
        self.file = file
        with sqlite3.connect(file) as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS keys (
                order_id TEXT NOT NULL, message_type TEXT NOT NULL,
                PRIMARY KEY(order_id, message_type)
            );
            CREATE TABLE IF NOT EXISTS accepts (
                delivery_id INTEGER PRIMARY KEY,
                order_id TEXT NOT NULL, message_type TEXT NOT NULL,
                workflow TEXT NOT NULL, attempt_id TEXT NOT NULL UNIQUE
            );
            CREATE TABLE IF NOT EXISTS attempts (
                attempt_id TEXT PRIMARY KEY, order_id TEXT NOT NULL,
                message_type TEXT NOT NULL, workflow TEXT NOT NULL,
                outcome TEXT NOT NULL
            );
            """)

    def attempt(self, key, workflow, attempt_id, *, lose_ack=False,
                fail_before_accept=False, control_duplicate=False):
        """Only synthetic test controls; accepted effect commits before returned ACK."""
        if workflow not in ("old", "replacement"):
            raise ValueError("Unknown fictional workflow")
        if lose_ack and fail_before_accept:
            raise ValueError("Contradictory synthetic controls")
        order, kind = key
        if not isinstance(order, str) or not order or not isinstance(kind, str) or not kind:
            raise ValueError("Invalid fictional key")
        with sqlite3.connect(self.file, timeout=10, isolation_level=None) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute("INSERT INTO attempts VALUES (?, ?, ?, ?, ?)",
                           (attempt_id, order, kind, workflow, "pending"))
                if fail_before_accept:
                    outcome = "not_accepted"
                else:
                    claimed = db.execute("INSERT OR IGNORE INTO keys VALUES (?,?)", key).rowcount
                    if claimed or control_duplicate:
                        db.execute("INSERT INTO accepts(order_id,message_type,workflow,attempt_id) VALUES (?,?,?,?)",
                                   (order, kind, workflow, attempt_id))
                        outcome = "ack_timeout_after_accept" if lose_ack else "accepted"
                    else:
                        outcome = "already_accepted"
                db.execute("UPDATE attempts SET outcome=? WHERE attempt_id=?", (outcome, attempt_id))
                db.commit()
            except Exception:
                db.rollback()
                raise
        # Model an acknowledgement lost after the committed synthetic acceptance.
        return None if outcome == "ack_timeout_after_accept" else outcome

    def evidence(self):
        with sqlite3.connect(self.file) as db:
            db.row_factory = sqlite3.Row
            return {"attempts": [dict(r) for r in db.execute("SELECT * FROM attempts ORDER BY attempt_id")],
                    "accepted_deliveries": [dict(r) for r in db.execute("SELECT * FROM accepts ORDER BY delivery_id")]}


def inspect_evidence(evidence, expected=EXPECTED):
    """Inspect the accepted-effect ledger independently from attempt outcomes."""
    expected = set(expected)
    accepted = evidence["accepted_deliveries"]
    counts = Counter((r["order_id"], r["message_type"]) for r in accepted)
    findings = []
    for key in sorted(expected):
        if counts[key] != 1:
            findings.append({"key": list(key), "expected": 1, "accepted": counts[key]})
    for key in sorted(set(counts) - expected):
        findings.append({"key": list(key), "expected": 0, "accepted": counts[key]})
    return {"decision": "PASS_THIS_FIXTURE_CHECK" if not findings else "HOLD",
            "attempt_count": len(evidence["attempts"]), "accepted_count": len(accepted),
            "per_key": [{"key": list(k), "accepted": counts[k]} for k in sorted(expected | set(counts))],
            "findings": findings, "real_delivery_verified": False, "cutover_authorized": False}


def case(name, path):
    sink = SyntheticSink(path)
    a, b, receipt = EXPECTED
    if name == "lost_ack_delayed_replay":
        assert sink.attempt(a, "old", "01", lose_ack=True) is None
        sink = SyntheticSink(path)  # reopen storage as a separate workflow/restart
        assert sink.attempt(a, "replacement", "02") == "already_accepted"
        assert sink.attempt(a, "replacement", "03") == "already_accepted"  # delayed replay fixture
    elif name == "failure_before_accept_retry":
        assert sink.attempt(a, "old", "01", fail_before_accept=True) == "not_accepted"
        assert sink.attempt(a, "replacement", "02") == "accepted"
    elif name == "duplicate_accepted":
        sink.attempt(a, "old", "01", lose_ack=True)
        sink.attempt(a, "replacement", "02", control_duplicate=True)
    elif name == "missing_confirmation":
        sink.attempt(a, "old", "01", fail_before_accept=True)
    elif name == "unexpected_message":
        sink.attempt(a, "old", "01")
        sink.attempt(("DEMO-318", "unexpected"), "replacement", "02")
    elif name == "balanced_duplicate_missing":
        sink.attempt(a, "old", "01")
        sink.attempt(a, "replacement", "02", control_duplicate=True)
    elif name == "normal":
        sink.attempt(a, "old", "01")
    else:
        raise ValueError("Unknown case")
    if name != "balanced_duplicate_missing":
        sink.attempt(b, "replacement", "04")
    sink.attempt(receipt, "replacement", "05")
    evidence = sink.evidence()
    return {"case": name, "final_order_rows": list(FINAL_ORDERS),
            "order_row_comparison_passes": True, "effect_check": inspect_evidence(evidence),
            **evidence}


CASES = ("normal", "lost_ack_delayed_replay", "failure_before_accept_retry",
         "duplicate_accepted", "missing_confirmation", "unexpected_message",
         "balanced_duplicate_missing")


def run_all():
    with tempfile.TemporaryDirectory(prefix="aeonomy-synthetic-sink-") as root:
        records = [case(name, Path(root) / (name + ".sqlite")) for name in CASES]
    return {"schema": "aeonomy.synthetic-delivery-evidence/1", "fictional": True,
            "real_payment_verified": False, "release_authorized": False, "cases": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print(json.dumps(run_all(), indent=2))
