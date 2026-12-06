"""Disposable CI PostgreSQL only: never run against a hosted/customer database."""
import concurrent.futures, os, re, subprocess, unittest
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
MANIFEST_QUERY="SELECT claim_count, digest_hex FROM ae_replay_private.review_manifest_v1();"
def resume_settings(checkpoint, manifest, script):
    manifest=manifest.decode() if isinstance(manifest,bytes) else manifest
    count,digest=manifest.strip().split('|')
    if not (re.fullmatch(r'[1-9][0-9]{0,5}',count)
            and re.fullmatch(r'[0-9a-f]{64}',digest)
            and re.fullmatch(r'[0-9a-f]{64}',checkpoint)):
        raise AssertionError('invalid disposable trusted manifest framing')
    return (f"SET ae_replay_review.expected_checkpoint = '{checkpoint}';\n"
            f"SET ae_replay_review.expected_count = '{count}';\n"
            f"SET ae_replay_review.expected_digest = '{digest}';\n"+script)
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
        resume = (ROOT/'services/agent-work-covenant-2047/postgres-replay-resume-review.sql').read_text()
        query(resume,False)
        query("SET ROLE ae_replay_writer; SELECT ae_replay_private.reserve('%s','%s');"%(KEY,EXP),False)
        stale_checkpoint = '0'*64
        self.assertEqual(query(
            f"SELECT EXISTS (SELECT 1 FROM ae_replay_private.claims WHERE replay_key = '{stale_checkpoint}');"),'f')
        query(f"SET ae_replay_review.expected_checkpoint = '{stale_checkpoint}';\n" + resume,False)
        query("SET ROLE ae_replay_writer; SELECT replay_key FROM ae_replay_private.claims;",False)
        query("SET ROLE ae_replay_writer; INSERT INTO ae_replay_private.claims(replay_key,expires_at) VALUES ('%s','%s');"%('d'*64,EXP),False)
        query(f"SET ae_replay_review.expected_checkpoint = '{KEY}';\n" + resume,False)
        query("SET ROLE ae_replay_writer; SELECT replay_key FROM ae_replay_private.claims;",False)
        query(resume_settings(KEY,query(MANIFEST_QUERY),resume))
        query('SET ROLE ae_replay_writer; ' + MANIFEST_QUERY,False)
        self.assertEqual(reserve(),'f'); self.assertEqual(reserve('c'*64),'t')
        self.assertEqual(reserve('d'*64),'t')
    def test_07_invalid_key_rejected(self):
        query("SET ROLE ae_replay_writer; SELECT ae_replay_private.reserve('bad','%s');"%EXP,False)
    def test_08_stale_snapshot_fails_checkpoint_gate(self):
        # Synthetic snapshots in the disposable database only; never restore
        # or route requests to a real ledger in this test.
        before, after = 'e' * 64, 'f' * 64
        rows = query(f"""
BEGIN;
SET LOCAL ROLE ae_replay_writer;
SELECT ae_replay_private.reserve('{before}', '{EXP}');
RESET ROLE;
CREATE TEMP TABLE review_stale_keys ON COMMIT DROP AS
  SELECT replay_key FROM ae_replay_private.claims;
SET LOCAL ROLE ae_replay_writer;
SELECT ae_replay_private.reserve('{after}', '{EXP}');
RESET ROLE;
SELECT EXISTS (SELECT 1 FROM review_stale_keys WHERE replay_key = '{before}');
SELECT EXISTS (SELECT 1 FROM review_stale_keys WHERE replay_key = '{after}');
SELECT EXISTS (SELECT 1 FROM ae_replay_private.claims WHERE replay_key = '{after}');
ROLLBACK;
""").splitlines()
        # Both writes succeeded in the fixture. The stale copy looks populated,
        # but a required checkpoint obtained independently is absent.
        self.assertEqual(rows, ['t', 't', 't', 'f', 't'])
        self.assertEqual(query(
            f"SELECT EXISTS (SELECT 1 FROM ae_replay_private.claims WHERE replay_key IN ('{before}','{after}'));"),
            'f')  # The fixture never persists.
    def test_09_logical_restore_into_separate_disposable_databases(self):
        assert (os.environ.get('PGHOST'), os.environ.get('PGPORT'), os.environ.get('PGUSER'),
                os.environ.get('PGDATABASE'), os.environ.get('PGPASSWORD')) == (
                '127.0.0.1','5432','replay_ci','replay91_ci','disposable_ci_only'), 'disposable service required'
        primary, stale, current = 'replay91_ci','replay91_restore_stale_ci','replay91_restore_current_ci'
        a,b,c = '1'*64,'2'*64,'3'*64
        db_root=ROOT/'services/agent-work-covenant-2047'
        cols='replay_key, expires_at, claimed_at'
        export=f'COPY (SELECT {cols} FROM ae_replay_private.claims ORDER BY replay_key) TO STDOUT WITH (FORMAT csv);'
        import_rows=f'COPY ae_replay_private.claims ({cols}) FROM STDIN WITH (FORMAT csv);'
        role_bootstrap='CREATE ROLE ae_replay_writer NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;'
        bootstrap=(db_root/'postgres-replay-review.sql').read_text()
        self.assertEqual(bootstrap.count(role_bootstrap),1)
        pause=(db_root/'postgres-replay-pause-review.sql').read_text()
        resume=(db_root/'postgres-replay-resume-review.sql').read_text()

        def run(db, sql, content=None, expected_error=None):
            assert db in (primary,stale,current)
            env={k:v for k,v in os.environ.items() if not k.startswith('PG')}
            env.update(PGPASSWORD='disposable_ci_only',PGCONNECT_TIMEOUT='4')
            cmd=['psql','-X','-qAt','-v','ON_ERROR_STOP=1','-h','127.0.0.1','-p','5432','-U','replay_ci','-d',db,'-c',sql]
            result=subprocess.run(cmd,input=content,capture_output=True,timeout=15,env=env)
            if expected_error:
                self.assertNotEqual(result.returncode,0)
                self.assertIn(expected_error.encode(),result.stderr)
            elif result.returncode:
                self.fail('disposable restore command failed: '+result.stderr.decode(errors='replace'))
            return result.stdout

        self.assertEqual(run(primary,'SELECT current_database();').strip(),primary.encode())
        self.assertEqual(reserve(a),'t')
        earlier=run(primary,export)
        self.assertIn(a.encode(),earlier)
        self.assertNotIn(b.encode(),earlier)
        self.assertEqual(reserve(b),'t')
        authoritative=run(primary,export)
        self.assertIn(b.encode(),authoritative)
        self.assertNotEqual(earlier,authoritative)
        made=[]
        try:
            for target,snapshot in ((stale,earlier),(current,authoritative)):
                run(primary,f'CREATE DATABASE {target} TEMPLATE template0')
                made.append(target)
                self.assertEqual(run(target,'SELECT current_database();').strip(),target.encode())
                run(target,bootstrap.replace(role_bootstrap,'',1))
                run(target,pause)
                run(target,import_rows,snapshot)
                self.assertEqual(run(target,export),snapshot)
                run(target,"SET ROLE ae_replay_writer; SELECT replay_key FROM ae_replay_private.claims;",expected_error='permission denied')
            trusted_manifest=run(primary,MANIFEST_QUERY)
            resume_with_checkpoint=resume_settings(b,trusted_manifest,resume)
            run(stale,resume_with_checkpoint,expected_error='replay_continuity_not_confirmed')
            run(stale,f"SET ROLE ae_replay_writer; SELECT ae_replay_private.reserve('{c}','{EXP}');",expected_error='permission denied')
            self.assertEqual(run(stale,export),earlier)
            self.assertEqual(run(current,export),authoritative)  # reconcile every fixture tuple before resume
            run(current,f"DELETE FROM ae_replay_private.claims WHERE replay_key = '{a}';")
            self.assertEqual(run(current,f"SELECT EXISTS (SELECT 1 FROM ae_replay_private.claims WHERE replay_key = '{b}');").strip(),b't')
            run(current,resume_with_checkpoint,expected_error='replay_manifest_not_confirmed')
            run(current,"SET ROLE ae_replay_writer; SELECT replay_key FROM ae_replay_private.claims;",expected_error='permission denied')
            older_row=run(primary,f"COPY (SELECT {cols} FROM ae_replay_private.claims WHERE replay_key = '{a}') TO STDOUT WITH (FORMAT csv);")
            run(current,import_rows,older_row)
            run(current,f"UPDATE ae_replay_private.claims SET claimed_at = claimed_at + interval '1 second' WHERE replay_key = '{a}';")
            run(current,resume_with_checkpoint,expected_error='replay_manifest_not_confirmed')
            run(current,f"UPDATE ae_replay_private.claims SET claimed_at = claimed_at - interval '1 second' WHERE replay_key = '{a}';")
            self.assertEqual(run(current,export),authoritative)
            run(current,resume_with_checkpoint)
            self.assertEqual(run(current,f"SET ROLE ae_replay_writer; SELECT ae_replay_private.reserve('{b}','{EXP}');").strip(),b'f')
            self.assertEqual(run(current,f"SET ROLE ae_replay_writer; SELECT ae_replay_private.reserve('{c}','{EXP}');").strip(),b't')
            self.assertEqual(run(primary,export),authoritative)  # the restore never changes the source
        finally:
            for target in reversed(made):
                run(primary,f'DROP DATABASE {target}')
    def test_10_manifest_independent_reference_and_timezone(self):
        # Independent Python calculation from the authoritative disposable fixture.
        # Do not obtain the expected digest from the same SQL manifest function.
        import hashlib
        from datetime import datetime
        epoch = datetime(1970,1,1)
        def micros(value):
            delta = datetime.fromisoformat(value) - epoch
            return delta.days*86400000000 + delta.seconds*1000000 + delta.microseconds
        rows = query("""
SET TIME ZONE 'UTC';
SET DateStyle TO 'ISO, YMD';
SELECT replay_key, expires_at AT TIME ZONE 'UTC', claimed_at AT TIME ZONE 'UTC'
FROM ae_replay_private.claims ORDER BY replay_key COLLATE "C";
""").splitlines()
        self.assertGreater(len(rows),0)
        chain = hashlib.sha256(b'agent-economy.replay-ledger.manifest.v1').digest()
        for row in rows:
            key, expiry, claimed = row.split('|')
            framed = f"{key}|{micros(expiry)}|{micros(claimed)}\n".encode('utf-8')
            chain = hashlib.sha256(chain + framed).digest()
        expected = f"{len(rows)}|{chain.hex()}"
        self.assertEqual(query(MANIFEST_QUERY), expected)
        self.assertEqual(query("SET TIME ZONE 'Pacific/Honolulu'; " + MANIFEST_QUERY), expected)
        self.assertEqual(query("SET TIME ZONE 'Asia/Kathmandu'; " + MANIFEST_QUERY), expected)
    def test_11_manifest_capacity_boundary_and_nonfinite_claimed_at(self):
        # Synthetic rows only, in the exact disposable CI service. Roll back
        # the entire exercise; never truncate or reset the existing ledger.
        assert (os.environ.get('PGHOST'), os.environ.get('PGPORT'), os.environ.get('PGUSER'),
                os.environ.get('PGDATABASE'), os.environ.get('PGPASSWORD')) == (
                '127.0.0.1','5432','replay_ci','replay91_ci','disposable_ci_only'), 'disposable service required'
        baseline = query(MANIFEST_QUERY)
        query("""
BEGIN;
SET LOCAL statement_timeout = '15s';
DO $test$
DECLARE
  n bigint;
  digest text;
BEGIN
  SELECT count(*) INTO n FROM ae_replay_private.claims;
  IF n < 1 OR n >= 100000 THEN
    RAISE EXCEPTION 'unexpected synthetic fixture size';
  END IF;
  INSERT INTO ae_replay_private.claims(replay_key, expires_at, claimed_at)
    SELECT lpad(to_hex(i), 64, '0'), '2026-11-19T12:05:00Z'::timestamptz,
           '2026-11-19T12:00:00Z'::timestamptz
    FROM generate_series(1, 100000 - n) AS g(i);
  SELECT m.claim_count, m.digest_hex INTO STRICT n, digest
    FROM ae_replay_private.review_manifest_v1() AS m;
  IF n <> 100000 OR digest IS NULL OR length(digest) <> 64
     OR digest ~ '[^0-9a-f]' THEN
    RAISE EXCEPTION 'manifest boundary failed';
  END IF;
  BEGIN
    INSERT INTO ae_replay_private.claims(replay_key, expires_at)
      VALUES (repeat('9',64), '2026-11-19T12:05:00Z');
    PERFORM * FROM ae_replay_private.review_manifest_v1();
    RAISE EXCEPTION 'unexpected manifest success above cap';
  EXCEPTION WHEN raise_exception THEN
    IF SQLERRM <> 'replay_manifest_limit_or_invalid_time' THEN RAISE; END IF;
  END;
  BEGIN
    UPDATE ae_replay_private.claims SET claimed_at = 'infinity'::timestamptz
      WHERE replay_key = lpad(to_hex(1),64,'0');
    PERFORM * FROM ae_replay_private.review_manifest_v1();
    RAISE EXCEPTION 'unexpected nonfinite timestamp success';
  EXCEPTION WHEN raise_exception THEN
    IF SQLERRM <> 'replay_manifest_limit_or_invalid_time' THEN RAISE; END IF;
  END;
END;
$test$;
ROLLBACK;
""")
        self.assertEqual(query(MANIFEST_QUERY), baseline)
if __name__=='__main__': unittest.main(verbosity=2)
