"""SQLite-only purchase reconciliation rehearsal; synthetic records, not a payment processor.

The receipt must come from a trusted verifier, not a caller-provided claim.
This fixture does not authorize a payment, establish real revenue, or test
x402 settlement, signatures, chain finality, or production database behavior.
"""
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

SCHEMA = """
CREATE TABLE quotes (
 id TEXT PRIMARY KEY, chain TEXT NOT NULL, asset TEXT NOT NULL,
 payer TEXT NOT NULL, payee TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount > 0),
 issued_at INTEGER NOT NULL, expires_at INTEGER NOT NULL CHECK(expires_at > issued_at)
);
CREATE TABLE reconciliations (
 quote_id TEXT PRIMARY KEY REFERENCES quotes(id),
 chain TEXT NOT NULL, tx TEXT NOT NULL, event_index INTEGER NOT NULL,
 UNIQUE(chain, tx, event_index)
);
"""
# These labels intentionally cannot be used as real blockchain addresses.
QUOTE = ("quote-a", "synthetic-test-chain", "fixture-token", "fixture-buyer",
         "fixture-seller", 5000, 100, 200)
RECEIPT = dict(chain=QUOTE[1], asset=QUOTE[2], payer=QUOTE[3],
               payee=QUOTE[4], amount=QUOTE[5], observed_at=150,
               tx="fixture-tx-a", event_index=0, final=True)


def reconcile(path, quote_id, receipt):
    """Test-only transaction: verify binding and claim the event atomically."""
    if receipt.get("final") is not True:
        return "unconfirmed"
    if type(receipt.get("amount")) is not int or receipt["amount"] <= 0:
        return "invalid_amount"
    if type(receipt.get("observed_at")) is not int:
        return "invalid_time"
    if type(receipt.get("event_index")) is not int or receipt["event_index"] < 0:
        return "invalid_event"
    if not isinstance(receipt.get("tx"), str) or not receipt["tx"].startswith("fixture-tx-"):
        return "invalid_event"
    with closing(sqlite3.connect(path, timeout=10)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        q = db.execute("SELECT chain, asset, payer, payee, amount, issued_at, expires_at "
                       "FROM quotes WHERE id=?", (quote_id,)).fetchone()
        if not q:
            return "unknown_quote"
        if tuple(receipt.get(k) for k in ("chain", "asset", "payer", "payee", "amount")) != q[:5]:
            return "terms_mismatch"
        if not q[5] <= receipt["observed_at"] < q[6]:
            return "outside_quote_window"
        prior = db.execute("SELECT chain,tx,event_index FROM reconciliations WHERE quote_id=?",
                           (quote_id,)).fetchone()
        event = (receipt["chain"], receipt["tx"], receipt["event_index"])
        if prior:
            return "already_reconciled" if prior == event else "quote_already_used"
        try:
            db.execute("INSERT INTO reconciliations VALUES (?,?,?,?)", (quote_id, *event))
        except sqlite3.IntegrityError:
            return "event_already_used"
        return "synthetic_reconciled"


class ReconciliationRehearsal(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "rehearsal.sqlite"
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript(SCHEMA)
            db.executemany("INSERT INTO quotes VALUES (?,?,?,?,?,?,?,?)",
                           [QUOTE, ("quote-b", *QUOTE[1:])])

    def verify(self, quote="quote-a", **overrides):
        return reconcile(self.path, quote, {**RECEIPT, **overrides})

    def count(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute("SELECT count(*) FROM reconciliations").fetchone()[0]

    def test_exact_terms_only(self):
        self.assertEqual(self.verify(), "synthetic_reconciled")
        self.assertEqual(self.count(), 1)

    def test_wrong_chain_token_payer_payee_or_amount(self):
        for key, value in [("chain", "other-chain"), ("asset", "other-token"),
                           ("payer", "other-buyer"), ("payee", "other-seller"),
                           ("amount", 4999), ("amount", 5001)]:
            with self.subTest(key=key, value=value):
                self.assertEqual(self.verify(**{key: value}), "terms_mismatch")
        self.assertEqual(self.count(), 0)

    def test_expired_and_preexisting_transfers(self):
        for ts in (99, 200, 201):
            self.assertEqual(self.verify(observed_at=ts), "outside_quote_window")
        self.assertEqual(self.count(), 0)

    def test_unconfirmed_or_malformed_event(self):
        self.assertEqual(self.verify(final=False), "unconfirmed")
        self.assertEqual(self.verify(amount=True), "invalid_amount")
        self.assertEqual(self.verify(amount=5000.0), "invalid_amount")
        self.assertEqual(self.verify(observed_at=True), "invalid_time")
        self.assertEqual(self.verify(event_index=-1), "invalid_event")
        self.assertEqual(self.verify(tx="not-a-fixture"), "invalid_event")
        self.assertEqual(self.count(), 0)

    def test_unknown_quote(self):
        self.assertEqual(self.verify(quote="missing"), "unknown_quote")
        self.assertEqual(self.count(), 0)

    def test_retry_does_not_double_count(self):
        self.assertEqual(self.verify(), "synthetic_reconciled")
        self.assertEqual(self.verify(), "already_reconciled")
        self.assertEqual(self.count(), 1)

    def test_event_cannot_pay_two_orders(self):
        self.assertEqual(self.verify(), "synthetic_reconciled")
        self.assertEqual(self.verify(quote="quote-b"), "event_already_used")
        self.assertEqual(self.count(), 1)

    def test_order_cannot_claim_another_event(self):
        self.assertEqual(self.verify(), "synthetic_reconciled")
        self.assertEqual(self.verify(tx="fixture-tx-b"), "quote_already_used")
        self.assertEqual(self.count(), 1)

    def test_concurrent_claims_one_event_two_orders(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda q: self.verify(quote=q), ["quote-a", "quote-b"]))
        self.assertCountEqual(results, ["synthetic_reconciled", "event_already_used"])
        self.assertEqual(self.count(), 1)

    def test_concurrent_retries_same_order(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: self.verify(), range(8)))
        self.assertEqual(results.count("synthetic_reconciled"), 1)
        self.assertEqual(results.count("already_reconciled"), 7)
        self.assertEqual(self.count(), 1)

    def test_distinct_events_reconcile_distinct_orders(self):
        self.assertEqual(self.verify(), "synthetic_reconciled")
        self.assertEqual(self.verify(quote="quote-b", event_index=1), "synthetic_reconciled")
        self.assertEqual(self.count(), 2)


if __name__ == "__main__":
    unittest.main()
