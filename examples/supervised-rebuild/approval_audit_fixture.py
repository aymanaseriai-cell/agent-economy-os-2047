"""Disposable supervised-approval contract specimen, not a Supabase migration.
Run: python3 examples/supervised-rebuild/approval_audit_fixture.py
No network or credentials. Snapshot/restore reopens a fresh in-memory database.
The caller must derive principal and timestamp from verified server context;
this fixture does not implement authentication, hosted RLS, or payment.
"""
import sqlite3
import unittest

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE authority(actor TEXT NOT NULL, team TEXT NOT NULL,
  active INTEGER NOT NULL CHECK(active IN (0,1)), PRIMARY KEY(actor, team));
CREATE TABLE machine_verdict(id TEXT PRIMARY KEY, team TEXT NOT NULL,
  submitter TEXT NOT NULL, digest TEXT NOT NULL CHECK(
    length(digest)=64 AND digest NOT GLOB '*[^0-9a-f]*'),
  verdict TEXT NOT NULL CHECK(verdict IN ('PASS','HOLD')));
CREATE TABLE supervisor_decision(verdict_id TEXT PRIMARY KEY
  REFERENCES machine_verdict(id), actor TEXT NOT NULL, digest TEXT NOT NULL,
  decision TEXT NOT NULL CHECK(decision IN ('APPROVE','REJECT')),
  reason TEXT NOT NULL CHECK(length(trim(reason)) BETWEEN 1 AND 500),
  decided_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')));
CREATE TRIGGER validate_decision BEFORE INSERT ON supervisor_decision
BEGIN
  SELECT CASE WHEN NOT EXISTS (
    SELECT 1 FROM machine_verdict m JOIN authority a
      ON a.team=m.team AND a.actor=NEW.actor AND a.active=1
    WHERE m.id=NEW.verdict_id AND m.digest=NEW.digest AND m.submitter<>NEW.actor
      AND (NEW.decision='REJECT' OR m.verdict='PASS')
  ) THEN RAISE(ABORT,'decision not permitted') END;
  SELECT CASE WHEN EXISTS (
    SELECT 1 FROM supervisor_decision d WHERE d.verdict_id=NEW.verdict_id
  ) THEN RAISE(ABORT,'decision already recorded') END;
END;
CREATE TRIGGER no_decision_update BEFORE UPDATE ON supervisor_decision
BEGIN SELECT RAISE(ABORT,'immutable decision'); END;
CREATE TRIGGER no_decision_delete BEFORE DELETE ON supervisor_decision
BEGIN SELECT RAISE(ABORT,'immutable decision'); END;
CREATE TRIGGER no_verdict_update BEFORE UPDATE ON machine_verdict
BEGIN SELECT RAISE(ABORT,'immutable verdict'); END;
CREATE TRIGGER no_verdict_delete BEFORE DELETE ON machine_verdict
BEGIN SELECT RAISE(ABORT,'immutable verdict'); END;
CREATE TRIGGER no_verdict_replace BEFORE INSERT ON machine_verdict
WHEN EXISTS (SELECT 1 FROM machine_verdict m WHERE m.id=NEW.id)
BEGIN SELECT RAISE(ABORT,'immutable verdict'); END;
"""
GOOD, OTHER = 'a' * 64, 'b' * 64

def decide(db, *, principal, verdict_id, artifact_digest, decision, reason):
    """principal is resolved by the server, not read from a submitted payload."""
    with db:
        db.execute("""INSERT INTO supervisor_decision
            (verdict_id,actor,digest,decision,reason) VALUES (?,?,?,?,?)""",
            (verdict_id,principal,artifact_digest,decision,reason))

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.executescript(SCHEMA)
        with self.db:
            self.db.executemany("INSERT INTO authority VALUES (?,?,?)",
                [('reviewer','a',1),('other-team','b',1),('revoked','a',0),('submitter','a',1)])
            self.db.executemany("INSERT INTO machine_verdict VALUES (?,?,?,?,?)",
                [('one','a','submitter',GOOD,'PASS'),('two','a','submitter',OTHER,'HOLD')])

    def record(self, **overrides):
        params=dict(principal='reviewer',verdict_id='one',artifact_digest=GOOD,
            decision='APPROVE', reason='Reviewed expected evidence.')
        decide(self.db, **(params | overrides))

    def assert_denied(self, **options):
        with self.assertRaises(sqlite3.IntegrityError):
            self.record(**options)
        self.assertEqual(self.db.execute("SELECT count(*) FROM supervisor_decision").fetchone()[0],0)

    def test_machine_verdict_alone_is_not_human_approval(self):
        self.assertEqual(self.db.execute("SELECT count(*) FROM supervisor_decision").fetchone()[0],0)
    def test_supervisor_can_approve_pass_with_audit_record(self):
        self.record()
        row=self.db.execute("SELECT verdict_id, actor, digest, decision, reason, decided_at FROM supervisor_decision").fetchone()
        self.assertEqual(row[:5],('one','reviewer',GOOD,'APPROVE','Reviewed expected evidence.'))
        self.assertRegex(row[5],r'^\d{4}-\d{2}-\d{2}T.*Z$')
    def test_unknown_user(self):
        self.assert_denied(principal='unknown')
    def test_cross_team(self):
        self.assert_denied(principal='other-team')
    def test_revoked_supervisor(self):
        self.assert_denied(principal='revoked')
    def test_separation_of_duties(self):
        self.assert_denied(principal='submitter')
    def test_digest_mismatch(self):
        self.assert_denied(artifact_digest=OTHER)
    def test_machine_hold_cannot_be_approved(self):
        self.assert_denied(verdict_id='two',artifact_digest=OTHER)
    def test_machine_hold_can_be_rejected(self):
        self.record(verdict_id='two',artifact_digest=OTHER,decision='REJECT')
        self.assertEqual(self.db.execute("SELECT decision FROM supervisor_decision").fetchone(),('REJECT',))
    def test_unknown_verdict(self):
        self.assert_denied(verdict_id='absent')
    def test_blank_reason(self):
        self.assert_denied(reason='  ')
    def test_terminal_and_immutable(self):
        self.record()
        with self.assertRaises(sqlite3.IntegrityError):
            self.record(decision='REJECT')
        for statement in (
            "UPDATE supervisor_decision SET reason='rewritten'",
            'DELETE FROM supervisor_decision',
            "INSERT OR REPLACE INTO supervisor_decision SELECT verdict_id,actor,digest,'REJECT',reason,decided_at FROM supervisor_decision",
            "UPDATE machine_verdict SET verdict='HOLD' WHERE id='one'",
            "DELETE FROM machine_verdict WHERE id='one'",
            "INSERT OR REPLACE INTO machine_verdict SELECT id,team,submitter,digest,'HOLD' FROM machine_verdict WHERE id='one'",
        ):
            with self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(statement)
    def test_snapshot_restore_retains_record_and_controls(self):
        self.record()
        with sqlite3.connect(':memory:') as restored:
            restored.deserialize(self.db.serialize())
            restored.execute('PRAGMA foreign_keys = ON')
            self.assertEqual(restored.execute('PRAGMA integrity_check').fetchone(),('ok',))
            self.assertEqual(restored.execute('SELECT * FROM supervisor_decision').fetchone(),
                self.db.execute('SELECT * FROM supervisor_decision').fetchone())
            with self.assertRaises(sqlite3.IntegrityError):
                restored.execute("DELETE FROM supervisor_decision")

if __name__ == '__main__':
    unittest.main(verbosity=2)
