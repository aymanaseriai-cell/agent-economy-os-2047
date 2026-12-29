// Single-host review adapter. Never use on an untrusted or shared network filesystem.
import {DatabaseSync} from 'node:sqlite';
import {openSync,closeSync,lstatSync,realpathSync} from 'node:fs';
import {isAbsolute,dirname} from 'node:path';
const schema = 'CREATE TABLE replay_claims (replay_key TEXT PRIMARY KEY NOT NULL, expires_at TEXT NOT NULL) WITHOUT ROWID';
const appId = 0x41454f53;
function checkPath(path) {
  if (typeof path !== 'string' || !isAbsolute(path) || realpathSync(dirname(path)) !== dirname(path)) throw Error('trusted_absolute_ledger_path_required');
  const dir = lstatSync(dirname(path));
  if (!dir.isDirectory() || (dir.mode & 0o077) !== 0 || (process.getuid && dir.uid !== process.getuid())) throw Error('private_ledger_directory_required');
}
function connect(path) {
  checkPath(path);
  const st = lstatSync(path);
  if (!st.isFile() || st.nlink !== 1 || (st.mode & 0o077) !== 0 || (process.getuid && st.uid !== process.getuid())) throw Error('private_regular_ledger_required');
  const db = new DatabaseSync(path);
  try {db.exec('PRAGMA busy_timeout=5000; PRAGMA synchronous=FULL; PRAGMA trusted_schema=OFF;');return db;}
  catch (e) {db.close();throw e;}
}
export function initializeReplayLedger(path) {
  checkPath(path);
  // Explicit, exclusive bootstrap. An existing or broken ledger is never reset.
  closeSync(openSync(path,'wx',0o600));
  const db=connect(path);
  try {db.exec('PRAGMA journal_mode=DELETE; BEGIN IMMEDIATE; '+schema+'; PRAGMA application_id='+appId+'; PRAGMA user_version=1; COMMIT;');}
  finally {db.close();}
}
export function openReplayLedger(path) {
  const db=connect(path);
  try {
    if (db.prepare('PRAGMA application_id').get().application_id!==appId || db.prepare('PRAGMA user_version').get().user_version!==1 || db.prepare('PRAGMA journal_mode').get().journal_mode!=='delete' || db.prepare("SELECT sql FROM sqlite_master WHERE type='table' AND name='replay_claims'").get()?.sql!==schema) throw Error('invalid_replay_ledger');
    const insert=db.prepare('INSERT INTO replay_claims(replay_key,expires_at) VALUES (?,?) ON CONFLICT(replay_key) DO NOTHING');
    return {reserveReplayKey(key,expiresAt) {
      if (typeof key!=='string'||!/^[a-f0-9]{64}$/.test(key)||typeof expiresAt!=='string'||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(expiresAt)||!Number.isFinite(Date.parse(expiresAt))||new Date(Date.parse(expiresAt)).toISOString().replace('.000Z','Z')!==expiresAt) throw Error('invalid_replay_claim');
      // No expiry-based deletion: a re-signed proof must not regain eligibility.
      return insert.run(key,expiresAt).changes===1;
    },close(){db.close();}};
  } catch(e){db.close();throw e;}
}
