"""Offline fiat invoice/settlement rehearsal, not an invoicing or banking service.

Only fictional fixed-currency, full-amount fixtures are accepted. This does
not verify bank records, authorize contracting, create invoices, handle FX
or partial transfers, or establish a lawful receiving channel.
"""
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

SCHEMA = """
CREATE TABLE invoices (
    id TEXT PRIMARY KEY, currency TEXT NOT NULL, gross_minor INTEGER NOT NULL
    CHECK(gross_minor>0), payer TEXT NOT NULL, beneficiary TEXT NOT NULL
);
CREATE TABLE settlement (
    invoice_id TEXT PRIMARY KEY REFERENCES invoices(id),
    bank_ref TEXT UNIQUE NOT NULL, gross_minor INTEGER NOT NULL,
    fee_minor INTEGER NOT NULL, net_minor INTEGER NOT NULL,
    CHECK(gross_minor>0 AND fee_minor>=0 AND net_minor>0
          AND gross_minor=fee_minor+net_minor)
);
CREATE TABLE fixture_reversal (
    invoice_id TEXT PRIMARY KEY REFERENCES settlement(invoice_id),
    reversal_ref TEXT NOT NULL UNIQUE
);
"""
INVOICE = ("fixture-invoice-a", "USD", 60000, "fixture-payer", "fixture-beneficiary")
BANK_RECORD = {
    "reference": "fixture-bank-credit-a", "source": "fixture-bank-statement",
    "state": "credited", "currency": "USD", "payer": "fixture-payer",
    "beneficiary": "fixture-beneficiary", "gross_minor": 60000,
    "fee_minor": 1500, "net_minor": 58500,
}

def reconcile_fixture(path, invoice, record):
    # Never accept a caller's payment screenshot as actual bank evidence.
    # The source label here is only a synthetic stand-in for authenticated bank data.
    if record.get("source") != "fixture-bank-statement" or record.get("state") != "credited":
        return "unconfirmed"
    reference = record.get("reference")
    if not isinstance(reference, str) or not reference.startswith("fixture-bank-credit-"):
        return "invalid_reference"
    if not isinstance(invoice, str) or not invoice.startswith("fixture-invoice-"):
        return "invalid_invoice"
    keys = ("gross_minor", "fee_minor", "net_minor")
    if any(type(record.get(k)) is not int or not 0 <= record[k] <= 10**12 for k in keys):
        return "invalid_amount"
    gross, fee, net = (record[k] for k in keys)
    if gross <= 0 or net <= 0 or gross != net + fee:
        return "invalid_amount"
    with closing(sqlite3.connect(path, timeout=10)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        expected = db.execute(
            "SELECT currency,gross_minor,payer,beneficiary FROM invoices WHERE id=?", (invoice,)
        ).fetchone()
        if not expected:
            return "unknown_invoice"
        if tuple(record.get(k) for k in ("currency", "gross_minor", "payer", "beneficiary")) != expected:
            return "terms_mismatch"
        prior = db.execute(
            "SELECT bank_ref,gross_minor,fee_minor,net_minor FROM settlement WHERE invoice_id=?", (invoice,)
        ).fetchone()
        evidence = (reference, gross, fee, net)
        if prior:
            if prior != evidence:
                return "invoice_already_used_or_drift"
            if db.execute("SELECT 1 FROM fixture_reversal WHERE invoice_id=?", (invoice,)).fetchone():
                return "credit_already_reversed"
            return "already_reconciled"
        # Handle only the expected uniqueness conflict; other integrity failures
        # must propagate and roll back, never masquerade as a duplicate credit.
        inserted = db.execute(
            "INSERT INTO settlement VALUES (?,?,?,?,?) ON CONFLICT(bank_ref) DO NOTHING",
            (invoice, *evidence),
        )
        return "synthetic_reconciled" if inserted.rowcount == 1 else "bank_reference_already_used"

def reverse_fixture(path, invoice, record):
    """Synthetic full reversal only; original fees assumed fully reversed too."""
    if record.get("source") != "fixture-bank-statement" or record.get("state") != "reversed":
        return "unconfirmed"
    ref, credit = record.get("reversal_ref"), record.get("reference")
    if not isinstance(ref, str) or not ref.startswith("fixture-bank-reversal-"):
        return "invalid_reference"
    if not isinstance(credit, str) or not credit.startswith("fixture-bank-credit-"):
        return "invalid_reference"
    if not isinstance(invoice, str) or not invoice.startswith("fixture-invoice-"):
        return "invalid_invoice"
    fields = ("gross_minor", "fee_minor", "net_minor")
    if any(type(record.get(k)) is not int or not 0 <= record[k] <= 10**12 for k in fields):
        return "invalid_amount"
    with closing(sqlite3.connect(path, timeout=10)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        original = db.execute(
            """SELECT s.bank_ref, i.currency, i.payer, i.beneficiary,
                      s.gross_minor, s.fee_minor, s.net_minor
               FROM settlement s JOIN invoices i ON i.id=s.invoice_id
               WHERE s.invoice_id=?""", (invoice,)).fetchone()
        if original is None:
            return "unknown_credit"
        expected = tuple(record.get(k) for k in ("reference", "currency", "payer", "beneficiary", *fields))
        if original != expected:
            return "terms_mismatch"
        prior = db.execute("SELECT reversal_ref FROM fixture_reversal WHERE invoice_id=?", (invoice,)).fetchone()
        if prior:
            return "already_reversed" if prior[0] == ref else "reversal_conflict"
        inserted = db.execute(
            "INSERT INTO fixture_reversal VALUES (?,?) ON CONFLICT(reversal_ref) DO NOTHING",
            (invoice, ref))
        return "synthetic_reversed" if inserted.rowcount == 1 else "reversal_reference_already_used"


class FiatReconciliationRehearsal(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "synthetic.sqlite"
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript(SCHEMA)
            db.executemany("INSERT INTO invoices VALUES (?,?,?,?,?)",
                           [INVOICE, ("fixture-invoice-b", *INVOICE[1:])])

    def verify(self, invoice=INVOICE[0], **overrides):
        return reconcile_fixture(self.path, invoice, {**BANK_RECORD, **overrides})

    def totals(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT count(*),coalesce(sum(gross_minor),0),"
                              "coalesce(sum(fee_minor),0),coalesce(sum(net_minor),0) FROM settlement").fetchone()

    def test_exact_gross_fees_and_net(self):
        self.assertEqual(self.verify(), "synthetic_reconciled")
        self.assertEqual(self.totals(), (1, 60000, 1500, 58500))

    def test_unconfirmed_and_untrusted_sources_rejected(self):
        for change in ({"state":"pending"}, {"state":"reversed"}, {"source":"customer-screenshot"}):
            self.assertEqual(self.verify(**change), "unconfirmed")
        self.assertEqual(self.totals(), (0,0,0,0))

    def test_currency_payer_beneficiary_and_partial_transfer_rejected(self):
        for change in ({"currency":"EUR"}, {"payer":"wrong"}, {"beneficiary":"wrong"},
                       {"gross_minor":30000,"net_minor":28500}):
            self.assertEqual(self.verify(**change), "terms_mismatch")
        self.assertEqual(self.totals(), (0,0,0,0))

    def test_bad_amount_types_negative_fee_and_unbalanced_net(self):
        for change in ({"gross_minor":True}, {"fee_minor":-1}, {"net_minor":58500.0},
                       {"net_minor":59000}, {"net_minor":0}, {"gross_minor":10**20}):
            self.assertEqual(self.verify(**change), "invalid_amount")
        self.assertEqual(self.totals(), (0,0,0,0))

    def test_unknown_invoice_and_nonfixture_reference(self):
        self.assertEqual(self.verify(invoice="fixture-invoice-absent"), "unknown_invoice")
        self.assertEqual(self.verify(reference="real-reference-not-permitted"), "invalid_reference")
        self.assertEqual(self.verify(invoice="nonfixture-invoice"), "invalid_invoice")

    def test_retry_cannot_inflate_totals(self):
        self.assertEqual(self.verify(), "synthetic_reconciled")
        self.assertEqual(self.verify(), "already_reconciled")
        self.assertEqual(self.totals(), (1,60000,1500,58500))

    def test_same_bank_reference_cannot_pay_two_invoices(self):
        self.assertEqual(self.verify(), "synthetic_reconciled")
        self.assertEqual(self.verify(invoice="fixture-invoice-b"), "bank_reference_already_used")
        self.assertEqual(self.totals(), (1,60000,1500,58500))

    def test_conflicting_evidence_for_reconciled_invoice_rejected(self):
        self.assertEqual(self.verify(), "synthetic_reconciled")
        self.assertEqual(self.verify(reference="fixture-bank-credit-b"), "invoice_already_used_or_drift")
        self.assertEqual(self.verify(fee_minor=1000,net_minor=59000), "invoice_already_used_or_drift")
        self.assertEqual(self.totals(), (1,60000,1500,58500))

    def test_concurrent_retries(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            result = list(pool.map(lambda _: self.verify(), range(8)))
        self.assertEqual(result.count("synthetic_reconciled"), 1)
        self.assertEqual(result.count("already_reconciled"), 7)
        self.assertEqual(self.totals(), (1,60000,1500,58500))

    def test_concurrent_two_invoice_claims(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            result = list(pool.map(lambda i: self.verify(invoice=i), [INVOICE[0],"fixture-invoice-b"]))
        self.assertCountEqual(result, ["synthetic_reconciled", "bank_reference_already_used"])
        self.assertEqual(self.totals(), (1,60000,1500,58500))

    def test_unexpected_integrity_failure_rolls_back_and_is_not_duplicate(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TRIGGER fixture_reject BEFORE INSERT ON settlement
                          BEGIN SELECT RAISE(ABORT, 'synthetic fault'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "synthetic fault"):
            self.verify()
        self.assertEqual(self.totals(), (0, 0, 0, 0))
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("DROP TRIGGER fixture_reject")
        self.assertEqual(self.verify(), "synthetic_reconciled")
        self.assertEqual(self.totals(), (1, 60000, 1500, 58500))

    def test_separate_bank_references_and_invoices(self):
        self.assertEqual(self.verify(), "synthetic_reconciled")
        self.assertEqual(self.verify(invoice="fixture-invoice-b",reference="fixture-bank-credit-b"), "synthetic_reconciled")
        self.assertEqual(self.totals(), (2,120000,3000,117000))

    def reverse(self, invoice=INVOICE[0], **overrides):
        return reverse_fixture(self.path, invoice, {
            **BANK_RECORD, "state": "reversed",
            "reversal_ref": "fixture-bank-reversal-a", **overrides})

    def active_totals(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute(
                """SELECT count(*),coalesce(sum(gross_minor),0),
                          coalesce(sum(fee_minor),0),coalesce(sum(net_minor),0)
                   FROM settlement s WHERE NOT EXISTS
                   (SELECT 1 FROM fixture_reversal r WHERE r.invoice_id=s.invoice_id)""").fetchone()

    def test_full_synthetic_reversal_retains_history_not_active_credit(self):
        self.assertEqual(self.verify(), "synthetic_reconciled")
        self.assertEqual(self.reverse(), "synthetic_reversed")
        self.assertEqual(self.active_totals(), (0,0,0,0))
        self.assertEqual(self.totals(), (1,60000,1500,58500))
        self.assertEqual(self.verify(), "credit_already_reversed")
        self.assertEqual(self.active_totals(), (0,0,0,0))

    def test_reversal_rejects_unconfirmed_mismatched_and_unknown_credit(self):
        self.assertEqual(self.reverse(), "unknown_credit")
        self.assertEqual(self.verify(), "synthetic_reconciled")
        for change, outcome in [
            ({"source":"customer-screenshot"}, "unconfirmed"),
            ({"state":"pending"}, "unconfirmed"),
            ({"reference":"fixture-bank-credit-b"}, "terms_mismatch"),
            ({"currency":"EUR"}, "terms_mismatch"),
            ({"net_minor":30000}, "terms_mismatch"),
            ({"gross_minor":True}, "invalid_amount"),
            ({"reversal_ref":"real-ref"}, "invalid_reference")]:
            self.assertEqual(self.reverse(**change), outcome)
        self.assertEqual(self.active_totals(), (1,60000,1500,58500))

    def test_concurrent_reversal_idempotency_and_conflict(self):
        self.assertEqual(self.verify(), "synthetic_reconciled")
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: self.reverse(), range(8)))
        self.assertEqual(results.count("synthetic_reversed"), 1)
        self.assertEqual(results.count("already_reversed"), 7)
        self.assertEqual(self.reverse(reversal_ref="fixture-bank-reversal-b"), "reversal_conflict")
        self.assertEqual(self.active_totals(), (0,0,0,0))

    def test_unexpected_reversal_integrity_failure_preserves_active_credit(self):
        self.assertEqual(self.verify(), "synthetic_reconciled")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TRIGGER fixture_reversal_reject BEFORE INSERT ON fixture_reversal
                          BEGIN SELECT RAISE(ABORT, 'synthetic reversal fault'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "synthetic reversal fault"):
            self.reverse()
        self.assertEqual(self.active_totals(), (1,60000,1500,58500))
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("DROP TRIGGER fixture_reversal_reject")
        self.assertEqual(self.reverse(), "synthetic_reversed")
        self.assertEqual(self.active_totals(), (0,0,0,0))

    def test_reversal_reference_cannot_cancel_two_credits(self):
        self.assertEqual(self.verify(), "synthetic_reconciled")
        self.assertEqual(self.verify(invoice="fixture-invoice-b", reference="fixture-bank-credit-b"), "synthetic_reconciled")
        self.assertEqual(self.reverse(), "synthetic_reversed")
        self.assertEqual(self.reverse(invoice="fixture-invoice-b", reference="fixture-bank-credit-b"),
                         "reversal_reference_already_used")
        self.assertEqual(self.active_totals(), (1,60000,1500,58500))
        self.assertEqual(self.reverse(invoice="fixture-invoice-b", reference="fixture-bank-credit-b",
                                     reversal_ref="fixture-bank-reversal-b"), "synthetic_reversed")
        self.assertEqual(self.active_totals(), (0,0,0,0))


if __name__ == "__main__":
    unittest.main()
