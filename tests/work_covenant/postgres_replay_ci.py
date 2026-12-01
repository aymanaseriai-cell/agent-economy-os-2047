"""Disposable CI PostgreSQL only: never run against a hosted/customer database."""
import concurrent.futures, os, subprocess, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
KEY='a'*64
EXP='2026-11-19T12:05:00Z'
def query(sql, expect=True):
    assert os.environ.get('PGHOST')=='127.0.0.1' and os.environ.get('PGDATABASE')=='replay91_ci', 'isolated CI database required'
    p=subprocess.run(['psql','-X','-qAt','-v','ON_ERROR_STOP=1','-c',sql],capture_output=True,text=True,timeout=20)
    if expect and p.returncode: raise RuntimeError(p.stderr)
    if not expect and not p.returncode: raise AssertionError('unexpected permission/validation success')
    return p.stdout.strip()
def reserve(key=KEY,expiry=EXP):
    return query("SET ROLE ae_replay_writer; SELECT ae_replay_private.reserve('%s','%s');"%(key,expiry))
class LedgerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        query((ROOT/'services/agent-work-covenant-2047/postgres-replay-review.sql').read_text())
    def test_01_concurrent_claims(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(lambda _:reserve(),range(8)))
        self.assertEqual(results.count('t'),1); self.assertEqual(results.count('f'),7)
    def test_02_reconnect_retains_claim(self):
        self.assertEqual(reserve(expiry='2026-11-20T12:05:00Z'),'f')
    def test_03_writer_cannot_modify(self):
        for statement in ['DELETE FROM ae_replay_private.claims','UPDATE ae_replay_private.claims SET expires_at=now()','TRUNCATE ae_replay_private.claims']:
            query('SET ROLE ae_replay_writer; '+statement,False)
        self.assertEqual(reserve(),'f')
    def test_04_public_role_denied(self):
        query('CREATE ROLE replay_ci_untrusted NOLOGIN;')
        query("SET ROLE replay_ci_untrusted; SELECT ae_replay_private.reserve('%s','%s');"%(KEY,EXP),False)
    def test_05_rollback_uncommitted_claim(self):
        k='b'*64
        self.assertEqual(query("BEGIN; SET ROLE ae_replay_writer; SELECT ae_replay_private.reserve('%s','%s'); ROLLBACK;"%(k,EXP)),'t')
        self.assertEqual(reserve(k),'t'); self.assertEqual(reserve(k),'f')
    def test_06_disable_and_reenable_preserves_state(self):
        query((ROOT/'services/agent-work-covenant-2047/postgres-replay-pause-review.sql').read_text())
        query("SET ROLE ae_replay_writer; SELECT ae_replay_private.reserve('%s','%s');"%(KEY,EXP),False)
        query("SET ROLE ae_replay_writer; INSERT INTO ae_replay_private.claims(replay_key,expires_at) VALUES ('%s','%s');"%('d'*64,EXP),False)
        query("SET ROLE ae_replay_writer; SELECT replay_key FROM ae_replay_private.claims;",False)
        query((ROOT/'services/agent-work-covenant-2047/postgres-replay-resume-review.sql').read_text())
        self.assertEqual(reserve(),'f'); self.assertEqual(reserve('c'*64),'t')
        self.assertEqual(reserve('d'*64),'t')
    def test_07_invalid_key_rejected(self):
        query("SET ROLE ae_replay_writer; SELECT ae_replay_private.reserve('bad','%s');"%EXP,False)
if __name__=='__main__': unittest.main(verbosity=2)
