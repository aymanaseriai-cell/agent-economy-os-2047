// Disposable CI database only. Never run against customer/hosted services.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {compileContract,evaluateContract} from '../../services/agent-work-covenant-2047/core.mjs';
import {CHALLENGE_SCHEMA,signingMessage,verifyChallengeBoundWork} from '../../services/agent-work-covenant-2047/challenge_guard.mjs';
import {createPostgresReplayStore} from '../../services/agent-work-covenant-2047/postgres-replay-store.mjs';
assert.equal(process.env.REPLAY_TEST_ONLY,'1');
assert.equal(process.env.PGHOST,'127.0.0.1');
assert.equal(process.env.PGDATABASE,'replay91_ci');
assert.equal(process.env.PGUSER,'replay_ci');
const {default:pg}=await import(pathToFileURL(process.env.REPLAY_PG_CLIENT).href);
const config={host:'127.0.0.1',port:5432,database:'replay91_ci',user:'replay_app_ci',password:'disposable_app_ci_only',max:2,connectionTimeoutMillis:3000,query_timeout:8000};
const makePool=()=>new pg.Pool(config);
const b64=a=>Buffer.from(a).toString('base64url');
async function fixture(task,content='{"ok":true}'){
  const compiled=await compileContract({task:{title:'Disposable integration',id:task},criteria:[{id:'json',type:'json_pointer_equals',artifact:'data.json',pointer:'/ok',expected:true}]});
  const submission={artifacts:[{name:'data.json',content}]};
  const proof=await evaluateContract({...compiled,submission});
  const pair=await crypto.subtle.generateKey({name:'Ed25519'},true,['sign','verify']);
  const envelope={schema:CHALLENGE_SCHEMA,audience:'synthetic.example/v1',task_id:task,contract_id:compiled.contract_id,proof_id:proof.proof_id,nonce:'AbCdEfGhIjKlMnOpQrStUv01234567',issued_at:'2026-11-19T12:00:00Z',expires_at:'2026-11-19T12:05:00Z'};
  const sign=async e=>b64(await crypto.subtle.sign('Ed25519',pair.privateKey,new TextEncoder().encode(signingMessage(e))));
  return {sign,input:{contract:compiled.contract,contract_id:compiled.contract_id,submission,envelope,signature_b64url:await sign(envelope),trusted_public_key_b64url:b64(await crypto.subtle.exportKey('raw',pair.publicKey)),expected_audience:envelope.audience,expected_task_id:task,expected_nonce:envelope.nonce,now_ms:Date.parse('2026-11-19T12:01:00Z')}};
}
const manifestAnchor=()=>execFileSync('psql',['-X','-qAt','-v','ON_ERROR_STOP=1','-c',
  'SELECT claim_count,digest_hex FROM ae_replay_private.review_manifest_v1()'],{timeout:10000,encoding:'utf8'}).trim();
function adminScript(name, checkpoint, manifest){
  const sql=readFileSync(new URL('../../services/agent-work-covenant-2047/'+name,import.meta.url),'utf8');
  if (checkpoint!==undefined) assert.match(checkpoint,/^[0-9a-f]{64}$/);
  let prefix=checkpoint===undefined?'':"SET ae_replay_review.expected_checkpoint = '"+checkpoint+"';\n";
  if (manifest!==undefined) {
    assert.match(manifest,/^[1-9][0-9]{0,5}\|[0-9a-f]{64}$/);
    const [count,digest]=manifest.split('|');
    prefix+="SET ae_replay_review.expected_count = '"+count+"';\n";
    prefix+="SET ae_replay_review.expected_digest = '"+digest+"';\n";
  }
  execFileSync('psql',['-X','-q','-v','ON_ERROR_STOP=1'],{input:prefix+sql,timeout:10000,stdio:'pipe'});
}
test('real restricted pools: signed proof race, reconnect and re-sign replay',async()=>{
  const {input,sign}=await fixture('pg-real-race');
  const pools=Array.from({length:8},makePool);
  try{
    const roles=await pools[0].query("SELECT current_user AS role, rolsuper, rolbypassrls FROM pg_roles WHERE rolname=current_user");
    assert.equal(roles.rows[0].role,'replay_app_ci');assert.equal(roles.rows[0].rolsuper,false);assert.equal(roles.rows[0].rolbypassrls,false);
    const settled=await Promise.allSettled(pools.map(pool=>verifyChallengeBoundWork({...input,reserveReplayKey:createPostgresReplayStore(pool)})));
    assert.equal(settled.filter(x=>x.status==='fulfilled').length,1);
    assert.equal(settled.filter(x=>x.status==='rejected'&&/replay_detected_or_store_unavailable/.test(String(x.reason))).length,7);
    const receipt=settled.find(x=>x.status==='fulfilled').value;
    assert.equal(receipt.payment_verified,false);assert.equal(receipt.buyer_acceptance_verified,false);
  }finally{await Promise.all(pools.map(p=>p.end()));}
  const next=makePool();
  try{
    const env={...input.envelope,nonce:'0987654321vUtSrQpOnMlKjIhGfEdC'};
    await assert.rejects(verifyChallengeBoundWork({...input,envelope:env,expected_nonce:env.nonce,signature_b64url:await sign(env),reserveReplayKey:createPostgresReplayStore(next)}),/replay_detected_or_store_unavailable/);
  }finally{await next.end();}
});
test('signed ambiguous JSON rejected before any database reservation',async()=>{
  const {input}=await fixture('pg-real-ambiguous','{"ok":false,"ok":true}');
  const pool=makePool();let calls=0;
  try{
    const reserve=createPostgresReplayStore(pool);
    await assert.rejects(verifyChallengeBoundWork({...input,reserveReplayKey:async(...args)=>{calls++;return reserve(...args);}}),/local_evidence_checks_failed/);
    assert.equal(calls,0);
  }finally{await pool.end();}
});
test('pause denies real pool, resume preserves old claim and allows new',async()=>{
  const old=await fixture('pg-real-pause-old'), fresh=await fixture('pg-real-pause-new');
  const pool=makePool(),reserve=createPostgresReplayStore(pool);
  try{
    const oldReceipt=await verifyChallengeBoundWork({...old.input,reserveReplayKey:reserve});
    const trustedManifest=manifestAnchor();
    adminScript('postgres-replay-pause-review.sql');
    try{
      await assert.rejects(verifyChallengeBoundWork({...fresh.input,reserveReplayKey:reserve}),/replay_store_unavailable/);
      await assert.rejects(pool.query("SELECT replay_key FROM ae_replay_private.claims"),/permission denied/);
      assert.throws(()=>adminScript('postgres-replay-resume-review.sql','0'.repeat(64)),/replay_continuity_not_confirmed/);
      await assert.rejects(verifyChallengeBoundWork({...fresh.input,reserveReplayKey:reserve}),/replay_store_unavailable/);
    }finally{adminScript('postgres-replay-resume-review.sql',oldReceipt.replay_key,trustedManifest);}
    await assert.rejects(verifyChallengeBoundWork({...old.input,reserveReplayKey:reserve}),/replay_detected_or_store_unavailable/);
    const receipt=await verifyChallengeBoundWork({...fresh.input,reserveReplayKey:reserve});
    assert.equal(receipt.status,'single_use_proof_reference_accepted');
  }finally{await pool.end();}
});

import {createConfiguredChallengeResolver,createServerBoundWorkVerifier} from '../../services/agent-work-covenant-2047/server-bound-work-verifier.mjs';
test('configured server context and real restricted PostgreSQL adapter compose end to end',async()=>{
 const {input,sign}=await fixture('pg-server-bound-review');
 const now=Math.floor(Date.now()/1000)*1000,iso=t=>new Date(t).toISOString().replace('.000Z','Z');
 const envelope={...input.envelope,issued_at:iso(now-1000),expires_at:iso(now+120000)};
 const body={contract:input.contract,contract_id:input.contract_id,submission:input.submission,envelope,signature_b64url:await sign(envelope)};
 const c={user_id:'synthetic-ci-principal',contract_id:input.contract_id,audience:envelope.audience,task_id:envelope.task_id,nonce:envelope.nonce,issued_at:envelope.issued_at,expires_at:envelope.expires_at,public_key_b64url:input.trusted_public_key_b64url};
 const pool=makePool();
 try{
  const resolveContext=createConfiguredChallengeResolver(JSON.stringify([c]));
  const verify=createServerBoundWorkVerifier({pool,resolveContext});
  await assert.rejects(verify('wrong-principal',body),/registered_challenge_required/);
  const receipt=await verify(c.user_id,body);
  assert.equal(receipt.status,'single_use_proof_reference_accepted');assert.equal(receipt.payment_verified,false);
  await assert.rejects(verify(c.user_id,body),/replay_detected_or_store_unavailable/);
 }finally{await pool.end();}
});

import {createPostgresChallengeResolver} from '../../services/agent-work-covenant-2047/server-bound-work-verifier.mjs';
test('persistent registry: independent reader, signed proof, repeat and revocation',async()=>{
 // This file is guarded above against any non-disposable host/database/login.
 const sql=readFileSync(new URL('../../services/agent-work-covenant-2047/postgres-challenge-registry-review.sql',import.meta.url),'utf8');
 execFileSync('psql',['-X','-q','-v','ON_ERROR_STOP=1'],{input:sql,timeout:10000,stdio:'pipe'});
 execFileSync('psql',['-X','-q','-v','ON_ERROR_STOP=1','-c',"CREATE ROLE registry_app_ci LOGIN PASSWORD 'disposable_registry_ci_only' NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT NOBYPASSRLS; GRANT ae_challenge_reader TO registry_app_ci;"],{timeout:10000,stdio:'pipe'});
 const registry=new pg.Pool({...config,user:'registry_app_ci',password:'disposable_registry_ci_only'});
 const owner=new pg.Pool({...config,user:'replay_ci',password:'disposable_ci_only'});
 const replay=makePool();
 try{
  const {input,sign}=await fixture('pg-persistent-registry');
  const now=Math.floor(Date.now()/1000)*1000,iso=t=>new Date(t).toISOString().replace('.000Z','Z');
  const e={...input.envelope,issued_at:iso(now-1000),expires_at:iso(now+120000)};
  const id='synthetic-persistent-ci';
  await owner.query('INSERT INTO ae_challenge_private.registered_challenges(nonce,user_id,contract_id,audience,task_id,public_key_b64url,issued_at,expires_at) VALUES($1,$2,$3,$4,$5,$6,$7,$8)',[e.nonce,id,e.contract_id,e.audience,e.task_id,input.trusted_public_key_b64url,e.issued_at,e.expires_at]);
  await assert.rejects(replay.query('SELECT nonce FROM ae_challenge_private.registered_challenges'),/permission denied/);
  await assert.rejects(registry.query('UPDATE ae_challenge_private.registered_challenges SET revoked_at=now()'),/permission denied/);
  await assert.rejects(registry.query('SELECT ae_replay_private.reserve($1,$2)', ['a'.repeat(64),e.expires_at]),/permission denied/);
  const resolveContext=createPostgresChallengeResolver(registry);
  const verify=createServerBoundWorkVerifier({pool:replay,resolveContext});
  const body={contract:input.contract,contract_id:input.contract_id,submission:input.submission,envelope:e,signature_b64url:await sign(e)};
  await assert.rejects(verify('wrong-user',body),/registered_challenge_required/);
  const receipt=await verify(id,body);assert.equal(receipt.status,'single_use_proof_reference_accepted');
  await assert.rejects(verify(id,body),/replay_detected_or_store_unavailable/);
  await owner.query('UPDATE ae_challenge_private.registered_challenges SET revoked_at=now() WHERE nonce=$1',[e.nonce]);
  assert.equal(await resolveContext(id,e.nonce),null);
  await assert.rejects(verify(id,body),/registered_challenge_required/);
 }finally{await Promise.all([registry.end(),owner.end(),replay.end()]);}
});

import {createAtomicPostgresWorkVerifier} from '../../services/agent-work-covenant-2047/server-bound-work-verifier.mjs';
test('revocation commits while signed claim waits: atomic recheck denies it',async()=>{
 const owner=new pg.Pool({...config,user:'replay_ci',password:'disposable_ci_only'});
 const {input,sign}=await fixture('pg-atomic-revocation');
 const now=Math.floor(Date.now()/1000)*1000,iso=t=>new Date(t).toISOString().replace('.000Z','Z');
 const e={...input.envelope,nonce:'AtomicRevocationFixture00000001',issued_at:iso(now-1000),expires_at:iso(now+120000)};
 const id='synthetic-atomic-ci';
 const body={contract:input.contract,contract_id:input.contract_id,submission:input.submission,envelope:e,signature_b64url:await sign(e)};
 const combined=new pg.Pool({...config,user:'replay_app_ci',max:2});
 let revoker;let pending;
 try{
  await owner.query('GRANT ae_challenge_reader TO replay_app_ci');
  await owner.query('INSERT INTO ae_challenge_private.registered_challenges(nonce,user_id,contract_id,audience,task_id,public_key_b64url,issued_at,expires_at) VALUES($1,$2,$3,$4,$5,$6,$7,$8)',[e.nonce,id,e.contract_id,e.audience,e.task_id,input.trusted_public_key_b64url,e.issued_at,e.expires_at]);
  const before=manifestAnchor();
  revoker=await owner.connect();await revoker.query('BEGIN');
  await revoker.query('UPDATE ae_challenge_private.registered_challenges SET revoked_at=now() WHERE nonce=$1',[e.nonce]);
  pending=createAtomicPostgresWorkVerifier(combined)(id,body).then(value=>({value}),error=>({error}));
  let waiting=false;
  for(let i=0;i<40;i++){
   const r=await owner.query("SELECT EXISTS (SELECT 1 FROM pg_locks l JOIN pg_stat_activity a USING(pid) WHERE l.locktype='advisory' AND NOT l.granted AND a.usename='replay_app_ci') AS waiting");
   if(r.rows[0].waiting){waiting=true;break}
   await new Promise(r=>setTimeout(r,25));
  }
  assert.equal(waiting,true,'expected actual overlapping advisory lock wait');
  await revoker.query('COMMIT');
  const result=await pending;assert.match(String(result.error),/replay_store_unavailable/);assert.equal(manifestAnchor(),before);
  await assert.rejects(owner.query('UPDATE ae_challenge_private.registered_challenges SET revoked_at=NULL WHERE nonce=$1',[e.nonce]),/registered_challenge_immutable/);
  await assert.rejects(combined.query('UPDATE ae_challenge_private.registered_challenges SET revoked_at=NULL WHERE nonce=$1',[e.nonce]),/permission denied/);
 }finally{
  if(revoker){await revoker.query('ROLLBACK').catch(()=>{});revoker.release()}
  if(pending)await pending;
  await Promise.all([owner.end(),combined.end()]);
 }
});

import {createTrustedChallengeRegistrar} from '../../services/agent-work-covenant-2047/server-bound-work-verifier.mjs';
test('session-bound issuer inserts only, wrong session denied, binding immutable',async()=>{
 const sql=readFileSync(new URL('../../services/agent-work-covenant-2047/postgres-session-bound-registry-review.sql',import.meta.url),'utf8');
 execFileSync('psql',['-X','-q','-v','ON_ERROR_STOP=1'],{input:sql,timeout:10000,stdio:'pipe'});
 execFileSync('psql',['-X','-q','-v','ON_ERROR_STOP=1','-c',"CREATE ROLE issuer_app_ci LOGIN PASSWORD 'disposable_issuer_ci_only' NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT NOBYPASSRLS; GRANT ae_challenge_issuer TO issuer_app_ci;"],{timeout:10000,stdio:'pipe'});
 const issuer=new pg.Pool({...config,user:'issuer_app_ci',password:'disposable_issuer_ci_only'});
 const owner=new pg.Pool({...config,user:'replay_ci',password:'disposable_ci_only'}),replay=makePool();
 try{
  const {input,sign}=await fixture('pg-session-bound-ci');
  const now=Math.floor(Date.now()/1000)*1000,iso=t=>new Date(t).toISOString().replace('.000Z','Z');
  const e={...input.envelope,nonce:'SessionBoundFixture0000000001',issued_at:iso(now-1000),expires_at:iso(now+120000)};
  const userId='11111111-1111-4111-8111-111111111111',sessionId='22222222-2222-4222-8222-222222222222',other='33333333-3333-4333-8333-333333333333';
  const identity={userId,sessionId,expiresAt:now/1000+180};
  const c={user_id:userId,contract_id:e.contract_id,audience:e.audience,task_id:e.task_id,nonce:e.nonce,public_key_b64url:input.trusted_public_key_b64url,issued_at:e.issued_at,expires_at:e.expires_at};
  const register=createTrustedChallengeRegistrar({issuerPool:issuer,sessionActive:async()=>true});
  assert.equal((await register(identity,c)).registered,true);
  await assert.rejects(issuer.query('SELECT session_id FROM ae_challenge_private.registered_challenges'),/permission denied/);
  await assert.rejects(issuer.query('UPDATE ae_challenge_private.registered_challenges SET revoked_at=now()'),/permission denied/);
  await assert.rejects(issuer.query('SELECT ae_replay_private.reserve($1,$2)',['a'.repeat(64),e.expires_at]),/permission denied/);
  await assert.rejects(owner.query('UPDATE ae_challenge_private.registered_challenges SET session_id=$1 WHERE nonce=$2',[other,e.nonce]),/registered_challenge_immutable/);
  const body={contract:input.contract,contract_id:input.contract_id,submission:input.submission,envelope:e,signature_b64url:await sign(e)};
  const before=manifestAnchor();
  await assert.rejects(createAtomicPostgresWorkVerifier(replay,{requiredSessionId:other})(userId,body),/replay_store_unavailable/);
  assert.equal(manifestAnchor(),before);
  const receipt=await createAtomicPostgresWorkVerifier(replay,{requiredSessionId:sessionId})(userId,body);
  assert.equal(receipt.status,'single_use_proof_reference_accepted');
 }finally{await Promise.all([issuer.end(),owner.end(),replay.end()]);}
});

import {createPostgresSessionChecker} from '../../services/agent-work-covenant-2047/server-bound-work-verifier.mjs';
test('private boolean session oracle via restricted login, synthetic disposable Auth-shaped table only',async()=>{
 // The file's startup guards require the loopback CI database. Never run this
 // fixture against any Supabase project or create synthetic provider Auth rows.
 execFileSync('psql',['-X','-q','-v','ON_ERROR_STOP=1','-c',"CREATE SCHEMA auth; REVOKE ALL ON SCHEMA auth FROM PUBLIC; CREATE TABLE auth.sessions(id uuid PRIMARY KEY,user_id uuid NOT NULL,not_after timestamptz); CREATE TABLE auth.users(id uuid PRIMARY KEY); ALTER TABLE auth.sessions ENABLE ROW LEVEL SECURITY; ALTER TABLE auth.users ENABLE ROW LEVEL SECURITY; REVOKE ALL ON auth.sessions,auth.users FROM PUBLIC;"],{timeout:10000,stdio:'pipe'});
 const sql=readFileSync(new URL('../../services/agent-work-covenant-2047/postgres-session-oracle-review.sql',import.meta.url),'utf8');
 execFileSync('psql',['-X','-q','-v','ON_ERROR_STOP=1'],{input:sql,timeout:10000,stdio:'pipe'});
 execFileSync('psql',['-X','-q','-v','ON_ERROR_STOP=1','-c',"CREATE ROLE session_app_ci LOGIN PASSWORD 'disposable_session_ci_only' NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT NOBYPASSRLS; GRANT ae_session_checker TO session_app_ci;"],{timeout:10000,stdio:'pipe'});
 const checker=new pg.Pool({...config,user:'session_app_ci',password:'disposable_session_ci_only'}),owner=new pg.Pool({...config,user:'replay_ci',password:'disposable_ci_only'}),replay=makePool();
 const userId='11111111-1111-4111-8111-111111111111',sessionId='22222222-2222-4222-8222-222222222222',other='33333333-3333-4333-8333-333333333333',identity={userId,sessionId,expiresAt:Math.floor(Date.now()/1000)+120};
 try{
  await owner.query('INSERT INTO auth.sessions(id,user_id,not_after) VALUES($1,$2,now()+interval \'2 minutes\')',[sessionId,userId]);
  const active=createPostgresSessionChecker(checker);
  assert.equal(await active(identity),true);
  assert.equal(await active({...identity,userId:other}),false);
  assert.equal(await active({...identity,sessionId:other}),false);
  await assert.rejects(checker.query('SELECT id FROM auth.sessions'),/permission denied/);
  await assert.rejects(checker.query('SELECT ae_replay_private.reserve($1,$2)',['a'.repeat(64),new Date().toISOString()]),/permission denied/);
  await assert.rejects(replay.query('SELECT ae_session_private.session_active($1,$2)',[sessionId,userId]),/permission denied/);
  await owner.query("UPDATE auth.sessions SET not_after=now()-interval '1 second' WHERE id=$1",[sessionId]);
  assert.equal(await active(identity),false);
  await owner.query("UPDATE auth.sessions SET not_after=NULL WHERE id=$1",[sessionId]);
  assert.equal(await active(identity),true);
  await owner.query('DELETE FROM auth.sessions WHERE id=$1',[sessionId]);
  assert.equal(await active(identity),false);
 }finally{await Promise.all([checker.end(),owner.end(),replay.end()]);}
});


test('function-only reservation: restricted concurrent callers, pause and checkpoint-guarded resume',async()=>{
 const sql=readFileSync(new URL('../../services/agent-work-covenant-2047/postgres-function-only-reservation-review.sql',import.meta.url),'utf8');
 execFileSync('psql',['-X','-q','-v','ON_ERROR_STOP=1'],{input:sql,timeout:10000,stdio:'pipe'});
 execFileSync('psql',['-X','-q','-v','ON_ERROR_STOP=1','-c',"CREATE ROLE verifier_app_ci LOGIN PASSWORD 'disposable_verifier_ci_only' NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT NOBYPASSRLS; GRANT ae_reservation_caller,ae_challenge_reader TO verifier_app_ci;"],{timeout:10000,stdio:'pipe'});
 const a=new pg.Pool({...config,user:'verifier_app_ci',password:'disposable_verifier_ci_only'}),b=new pg.Pool({...config,user:'verifier_app_ci',password:'disposable_verifier_ci_only'}),owner=new pg.Pool({...config,user:'replay_ci',password:'disposable_ci_only'});
 try{
  const r=await owner.query("SELECT NOT rolcanlogin AND NOT rolbypassrls AND NOT rolsuper AS restricted FROM pg_roles WHERE rolname='ae_reservation_owner'");assert.equal(r.rows[0].restricted,true);
  const roles=await a.query("SELECT has_any_column_privilege(current_user,(SELECT c.oid FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='ae_replay_private' AND c.relname='claims'),'SELECT,INSERT,UPDATE') AS table_access,has_function_privilege(current_user,(SELECT p.oid FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='ae_replay_private' AND p.proname='reserve' AND p.pronargs=2),'EXECUTE') AS old_exec");
  assert.equal(roles.rows[0].table_access,false);assert.equal(roles.rows[0].old_exec,false);
  const key='7'.repeat(64),fresh='8'.repeat(64),expiry=new Date(Date.now()+120000).toISOString();
  const reserve=(p,k)=>p.query('SELECT ae_reservation_private.reserve($1,$2) AS reserved',[k,expiry]);
  await assert.rejects(a.query('SELECT replay_key FROM ae_replay_private.claims'),/permission denied/);
  await assert.rejects(a.query('SELECT ae_replay_private.reserve($1,$2)',[key,expiry]),/permission denied/);
  await assert.rejects(a.query('SELECT ae_reservation_private.reserve($1,$2)',['bad',expiry]),/invalid_reservation/);
  const results=await Promise.all([reserve(a,key),reserve(b,key)]);
  assert.deepEqual(results.map(x=>x.rows[0].reserved).sort(),[false,true]);
  const anchor=manifestAnchor();
  adminScript('postgres-replay-pause-review.sql');
  try{
   await assert.rejects(reserve(a,fresh),/permission denied/);
   assert.equal(manifestAnchor(),anchor);
   assert.throws(()=>adminScript('postgres-replay-resume-review.sql','0'.repeat(64),anchor),/replay_continuity_not_confirmed/);
   await assert.rejects(reserve(b,fresh),/permission denied/);
  }finally{adminScript('postgres-replay-resume-review.sql',key,anchor)}
  assert.equal((await reserve(a,key)).rows[0].reserved,false);
  assert.equal((await reserve(b,fresh)).rows[0].reserved,true);
 }finally{await Promise.all([a.end(),b.end(),owner.end()])}
});

import {createClosedStagingWorkService} from '../../services/agent-work-covenant-2047/server-bound-work-verifier.mjs';
test('complete closed staging composition: real restricted DB pools with synthetic Auth SDK, reconnect and logout denial',async()=>{
 // Only the disposable CI synthetic Auth-shaped table is used.
 const owner=new pg.Pool({...config,user:'replay_ci',password:'disposable_ci_only'});
 const checker=()=>new pg.Pool({...config,user:'session_app_ci',password:'disposable_session_ci_only'});
 const issuerPool=()=>new pg.Pool({...config,user:'issuer_app_ci',password:'disposable_issuer_ci_only'});
 const userId='44444444-4444-4444-8444-444444444444',sessionId='55555555-5555-4555-8555-555555555555',other='66666666-6666-4666-8666-666666666666';
 const issuer='https://synthetic.supabase.co/auth/v1',token='synthetic.jwt.fixture',otherToken='synthetic.other.fixture';
 const now=Math.floor(Date.now()/1000),iso=s=>new Date(s*1000).toISOString().replace('.000Z','Z');
 const {input,sign}=await fixture('pg-composed-closed-staging');
 const assignmentConfig=JSON.stringify([{assignment_id:'approved-composition',user_id:userId,session_id:sessionId,contract_id:input.contract_id,
  audience:input.envelope.audience,task_id:input.envelope.task_id,public_key_b64url:input.trusted_public_key_b64url,issued_at:iso(now-1),expires_at:iso(now+300)}]);
 const auth={async getClaims(t){return {data:{claims:{iss:issuer,aud:'authenticated',role:'authenticated',sub:userId,session_id:t===token?sessionId:other,exp:now+180}}}},
 async getUser(){return {data:{user:{id:userId,role:'authenticated',is_anonymous:false,app_metadata:{ae_rebuild_preview:true}}}}}};
 let pools=[];
 const start=()=>{pools=[checker(),issuerPool(),new pg.Pool({...config,user:'verifier_app_ci',password:'disposable_verifier_ci_only'})];return createClosedStagingWorkService({auth,issuer,sessionPool:pools[0],issuerPool:pools[1],verifierPool:pools[2],assignmentConfig})};
 const stop=async()=>{await Promise.all(pools.map(p=>p.end()));pools=[]};
 try{
  await owner.query("INSERT INTO auth.sessions(id,user_id,not_after) VALUES($1,$3,now()+interval '3 minutes'),($2,$3,now()+interval '3 minutes')",[sessionId,other,userId]);
  let service=start();const before=manifestAnchor();
  await assert.rejects(service.issue(otherToken,'approved-composition'),/approved_assignment_required/);
  await assert.rejects(service.issue(token,'unknown'),/approved_assignment_required/);
  const registered=await service.issue(token,'approved-composition');
  assert.equal(registered.registered,true);
  const e={...input.envelope,nonce:registered.nonce,issued_at:registered.issued_at,expires_at:registered.expires_at};
  const body={contract:input.contract,contract_id:input.contract_id,submission:input.submission,envelope:e,signature_b64url:await sign(e)};
  await assert.rejects(service.verify(otherToken,body),/replay_store_unavailable/);
  assert.equal(manifestAnchor(),before);
  await stop();service=start();
  const receipt=await service.verify(token,body);
  assert.equal(receipt.status,'single_use_proof_reference_accepted');assert.equal(receipt.payment_verified,false);
  await stop();service=start();
  await assert.rejects(service.verify(token,body),/replay_detected_or_store_unavailable/);
  const after=manifestAnchor();assert.notEqual(after,before);
  await owner.query('DELETE FROM auth.sessions WHERE id=$1',[sessionId]);
  await assert.rejects(service.issue(token,'approved-composition'),/active_session_required/);
  await assert.rejects(service.verify(token,body),/active_session_required/);
  assert.equal(manifestAnchor(),after);
 }finally{await stop();await owner.query('DELETE FROM auth.sessions WHERE id IN ($1,$2)',[sessionId,other]);await owner.end()}
});

import {assertClosedStagingRuntimePools} from '../../services/agent-work-covenant-2047/server-bound-work-verifier.mjs';
test('startup guard accepts distinct restricted logins, denies swapped and owner connection',async()=>{
 const sessionPool=new pg.Pool({...config,user:'session_app_ci',password:'disposable_session_ci_only'});
 const issuerPool=new pg.Pool({...config,user:'issuer_app_ci',password:'disposable_issuer_ci_only'});
 const verifierPool=new pg.Pool({...config,user:'verifier_app_ci',password:'disposable_verifier_ci_only'});
 const owner=new pg.Pool({...config,user:'replay_ci',password:'disposable_ci_only'});
 const expectedLogins={checker:'session_app_ci',issuer:'issuer_app_ci',verifier:'verifier_app_ci'};
 const opts={sessionPool,issuerPool,verifierPool,expectedLogins};
 try{
  assert.equal(await assertClosedStagingRuntimePools(opts),true);
  await assert.rejects(assertClosedStagingRuntimePools({...opts,sessionPool:owner}),/runtime_privilege_check_failed:checker/);
  await assert.rejects(assertClosedStagingRuntimePools({...opts,sessionPool:issuerPool,issuerPool:sessionPool}),/runtime_privilege_check_failed:checker/);
 }finally{await Promise.all([sessionPool.end(),issuerPool.end(),verifierPool.end(),owner.end()])}
});


test('logical restore of full security registry and ledger into a separate disposable database',async()=>{
 // The exact CI guard at the top of this file is supplemented by an explicit
 // disposable service/credential check. Never restore to the hosted Rebuild.
 assert.equal(process.env.PGPORT,'5432');
 assert.equal(process.env.PGPASSWORD,'disposable_ci_only');
 const primary='replay91_ci', target='replay91_full_restore_ci';
 const files=['postgres-replay-review.sql','postgres-challenge-registry-review.sql',
  'postgres-session-bound-registry-review.sql','postgres-session-oracle-review.sql',
  'postgres-function-only-reservation-review.sql'];
 const source=name=>readFileSync(new URL('../../services/agent-work-covenant-2047/'+name,import.meta.url),'utf8');
 const run=(db,sql,input)=>{
  assert.ok([primary,target].includes(db));
  const env=Object.fromEntries(Object.entries(process.env).filter(([k])=>!k.startsWith('PG')));
  Object.assign(env,{PGPASSWORD:'disposable_ci_only',PGCONNECT_TIMEOUT:'4',PGTZ:'UTC'});
  return execFileSync('psql',['-X','-qAt','-v','ON_ERROR_STOP=1','-h','127.0.0.1','-p','5432','-U','replay_ci','-d',db,'-c',sql],{input,env,timeout:15000,stdio:['pipe','pipe','pipe']});
 };
 const rows=[
  ['ae_replay_private.claims','replay_key,expires_at,claimed_at','replay_key'],
  ['ae_challenge_private.registered_challenges','nonce,user_id,contract_id,audience,task_id,public_key_b64url,issued_at,expires_at,revoked_at,session_id','nonce']
 ];
 const exportTable=(db,[table,cols,order])=>run(db,'COPY (SELECT '+cols+' FROM '+table+' ORDER BY '+order+' COLLATE "C") TO STDOUT WITH (FORMAT csv)');
 const importTable=(db,[table,cols],bytes)=>run(db,'COPY '+table+' ('+cols+') FROM STDIN WITH (FORMAT csv)',bytes);
 const manifestSql='SELECT claim_count,digest_hex FROM ae_replay_private.review_manifest_v1()';
 const before=run(primary,manifestSql).toString().trim();
 assert.match(before,/^[1-9][0-9]{0,5}\|[0-9a-f]{64}$/);
 const snapshots=rows.map(t=>exportTable(primary,t));assert.ok(snapshots.every(x=>x.length>0));
 const checkpoint=run(primary,'SELECT replay_key FROM ae_replay_private.claims ORDER BY replay_key COLLATE "C" LIMIT 1').toString().trim();
 assert.match(checkpoint,/^[0-9a-f]{64}$/);
 assert.equal(run(primary,'SELECT current_database()').toString().trim(),primary);
 let made=false,pools=[];
 try{
  run(primary,'CREATE DATABASE '+target+' TEMPLATE template0');made=true;
  assert.equal(run(target,'SELECT current_database()').toString().trim(),target);
  run(target,'CREATE SCHEMA auth; REVOKE ALL ON SCHEMA auth FROM PUBLIC; CREATE TABLE auth.sessions(id uuid PRIMARY KEY,user_id uuid NOT NULL,not_after timestamptz); CREATE TABLE auth.users(id uuid PRIMARY KEY); ALTER TABLE auth.sessions ENABLE ROW LEVEL SECURITY; ALTER TABLE auth.users ENABLE ROW LEVEL SECURITY; REVOKE ALL ON auth.sessions,auth.users FROM PUBLIC;');
  // The two disposable databases share cluster-level roles. Skip only the
  // known CREATE ROLE lines and replay the remaining exact migration text.
  const expectedRoleCounts=[1,1,1,1,2];
  for(let i=0;i<files.length;i++){
   const sql=source(files[i]),pattern=/^CREATE ROLE ae_[a-z_]+ NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE (?:NOINHERIT|INHERIT) NOBYPASSRLS;$/gm;
   assert.equal((sql.match(pattern)||[]).length,expectedRoleCounts[i]);
   run(target,sql.replace(pattern,''));
  }
  run(target,source('postgres-replay-pause-review.sql'));
  for(let i=0;i<rows.length;i++)importTable(target,rows[i],snapshots[i]);
  for(let i=0;i<rows.length;i++)assert.deepEqual(exportTable(target,rows[i]),snapshots[i]);
  assert.equal(run(target,manifestSql).toString().trim(),before);
  assert.equal(run(target,'SELECT count(*) FROM auth.sessions').toString().trim(),'0');
  const checker=new pg.Pool({...config,database:target,user:'session_app_ci',password:'disposable_session_ci_only'});
  const issuerPool=new pg.Pool({...config,database:target,user:'issuer_app_ci',password:'disposable_issuer_ci_only'});
  const verifier=new pg.Pool({...config,database:target,user:'verifier_app_ci',password:'disposable_verifier_ci_only'});
  pools=[checker,issuerPool,verifier];
  const expiry=new Date(Date.now()+120000).toISOString(),fresh='a3'.repeat(32);
  const reserve=key=>verifier.query('SELECT ae_reservation_private.reserve($1,$2) AS reserved',[key,expiry]);
  await assert.rejects(reserve(fresh),/permission denied/);
  const [count,digest]=before.split('|');
  const settings=(d)=>"SET ae_replay_review.expected_checkpoint='"+checkpoint+"'; SET ae_replay_review.expected_count='"+count+"'; SET ae_replay_review.expected_digest='"+d+"';\n";
  const resume=source('postgres-replay-resume-review.sql');
  assert.throws(()=>run(target,settings('0'.repeat(64))+resume),/replay_manifest_not_confirmed/);
  await assert.rejects(reserve(fresh),/permission denied/);
  // Require the independently captured complete registry snapshot, not only a
  // matching ledger digest, before re-enabling reservations in this exercise.
  assert.deepEqual(exportTable(target,rows[1]),snapshots[1]);
  run(target,settings(digest)+resume);
  assert.equal(await assertClosedStagingRuntimePools({sessionPool:checker,issuerPool,verifierPool:verifier,
   expectedLogins:{checker:'session_app_ci',issuer:'issuer_app_ci',verifier:'verifier_app_ci'}}),true);
  const inactive=await checker.query('SELECT ae_session_private.session_active($1::uuid,$2::uuid) AS active',['55555555-5555-4555-8555-555555555555','44444444-4444-4444-8444-444444444444']);
  assert.equal(inactive.rows[0].active,false);
  assert.equal((await reserve(checkpoint)).rows[0].reserved,false);
  assert.equal((await reserve(fresh)).rows[0].reserved,true);
  assert.equal((await reserve(fresh)).rows[0].reserved,false);
  await assert.rejects(verifier.query('DELETE FROM ae_challenge_private.registered_challenges'),/permission denied/);
  await assert.rejects(issuerPool.query('SELECT replay_key FROM ae_replay_private.claims'),/permission denied/);
  assert.deepEqual(exportTable(target,rows[1]),snapshots[1]);
  assert.equal(run(primary,manifestSql).toString().trim(),before);
  for(let i=0;i<rows.length;i++)assert.deepEqual(exportTable(primary,rows[i]),snapshots[i]);
 }finally{
  await Promise.all(pools.map(p=>p.end()));
  if(made)run(primary,'DROP DATABASE '+target);
 }
});


test('abrupt PostgreSQL connection loss before and after commit preserves reservation semantics',async()=>{
 // Disposable native CI only. Terminate only the two test-owned backend
 // sessions; never invoke this against a hosted service or unrelated backend.
 assert.equal(process.env.REPLAY_TEST_ONLY,'1');
 assert.equal(process.env.PGHOST,'127.0.0.1');
 assert.equal(process.env.PGPORT,'5432');
 assert.equal(process.env.PGDATABASE,'replay91_ci');
 assert.equal(process.env.PGUSER,'replay_ci');
 assert.equal(process.env.PGPASSWORD,'disposable_ci_only');
 const verifierConfig={...config,user:'verifier_app_ci',password:'disposable_verifier_ci_only'};
 const owner=new pg.Pool({...config,user:'replay_ci',password:'disposable_ci_only'});
 const fresh=new pg.Pool(verifierConfig);
 const keyBefore='4ac1'.repeat(16),keyAfter='4ac2'.repeat(16);
 const expiry=new Date(Date.now()+120000).toISOString();
 const reserve=(c,key)=>c.query('SELECT ae_reservation_private.reserve($1,$2) AS reserved',[key,expiry]);
 const retained=async key=>(await owner.query('SELECT EXISTS(SELECT 1 FROM ae_replay_private.claims WHERE replay_key=$1) AS retained',[key])).rows[0].retained;
 const connections=[];
 async function connect(){
  const c=new pg.Client(verifierConfig);
  c.on('error',()=>{}); // expected forced backend disconnect in this test only
  connections.push(c);
  await c.connect();
  const identity=(await c.query('SELECT pg_backend_pid() AS pid,current_user AS role,current_database() AS db')).rows[0];
  assert.equal(identity.role,'verifier_app_ci');assert.equal(identity.db,'replay91_ci');
  assert.ok(Number.isInteger(identity.pid)&&identity.pid>0);
  return {c,pid:identity.pid};
 }
 async function terminate({c,pid}){
  // Verify exact target in pg_stat_activity and exclude own administrative backend.
  const result=await owner.query(
   "SELECT pg_terminate_backend(pid,5000) AS stopped FROM pg_stat_activity WHERE pid=$1 AND pid<>pg_backend_pid() AND datname='replay91_ci' AND usename='verifier_app_ci'",[pid]);
  assert.deepEqual(result.rows,[{stopped:true}]);
  await assert.rejects(c.query('SELECT 1'));
 }
 try{
  assert.equal(await retained(keyBefore),false);assert.equal(await retained(keyAfter),false);
  const a=await connect();
  await a.c.query('BEGIN');
  assert.equal((await reserve(a.c,keyBefore)).rows[0].reserved,true);
  assert.equal(await retained(keyBefore),false); // still uncommitted
  await terminate(a);
  assert.equal(await retained(keyBefore),false);
  assert.equal((await reserve(fresh,keyBefore)).rows[0].reserved,true);
  assert.equal((await reserve(fresh,keyBefore)).rows[0].reserved,false);
  const b=await connect();
  await b.c.query('BEGIN');
  assert.equal((await reserve(b.c,keyAfter)).rows[0].reserved,true);
  assert.equal((await b.c.query('COMMIT')).command,'COMMIT');
  assert.equal(await retained(keyAfter),true);
  await terminate(b);
  assert.equal(await retained(keyAfter),true);
  assert.equal((await reserve(fresh,keyAfter)).rows[0].reserved,false);
 }finally{
  await Promise.allSettled(connections.map(c=>c.end()));
  await Promise.all([fresh.end(),owner.end()]);
 }
});
