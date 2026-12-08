import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createPostgresReplayStore} from '../../services/agent-work-covenant-2047/postgres-replay-store.mjs';
const key='a'.repeat(64), expiry='2026-11-19T12:05:00Z';
function fixture({reserved=true,fail,malformed=false,unexpectedAt,unexpectedResult}={}){
 const calls=[];let released;
 const client={async query(q,params){calls.push([q,params]);if(q===fail)throw Error('connection failure');if(q===unexpectedAt)return unexpectedResult;if(q.startsWith('SELECT'))return {command:'SELECT',rows:malformed?[{reserved:'true'}]:[{reserved}]};return {command:q.startsWith('SET LOCAL')?'SET':q};},release(destroy){released=destroy;}};
 return {calls,get released(){return released;},reserve:createPostgresReplayStore({connect:async()=>client})};
}
test('returns true only after committed parameterized insert',async()=>{const f=fixture();assert.equal(await f.reserve(key,expiry),true);assert.deepEqual(f.calls[3][1],[key,expiry]);assert.equal(f.calls[4][0],'COMMIT');assert.equal(f.released,false);});
test('duplicate returns false after commit',async()=>{const f=fixture({reserved:false});assert.equal(await f.reserve(key,expiry),false);assert.equal(f.released,false);});
test('ambiguous commit fails closed and destroys connection',async()=>{const f=fixture({fail:'COMMIT'});await assert.rejects(f.reserve(key,expiry));assert.equal(f.released,true);});
test('malformed response never commits',async()=>{const f=fixture({malformed:true});await assert.rejects(f.reserve(key,expiry));assert.equal(f.calls.some(([q])=>q==='COMMIT'),false);assert.equal(f.released,true);});
test('rejects invalid inputs before connecting',async()=>{const f=fixture();await assert.rejects(f.reserve('bad',expiry));await assert.rejects(f.reserve(key,'2026-02-30T12:05:00Z'));assert.equal(f.calls.length,0);});
test('unavailable pool fails closed',async()=>{const reserve=createPostgresReplayStore({connect:async()=>{throw Error('offline')}});await assert.rejects(reserve(key,expiry));});

for(const [name,q,wrong] of [
 ['BEGIN','BEGIN',{command:'ROLLBACK'}],
 ['timeout',"SET LOCAL statement_timeout = '5s'",undefined],
 ['durability',"SET LOCAL synchronous_commit = 'on'",{command:'SELECT'}],
 ['reservation','SELECT ae_replay_private.reserve($1::text,$2::timestamptz) AS reserved',{command:'UPDATE',rows:[{reserved:true}]}]
]){
 test('unconfirmed '+name+' rejects before commit and destroys client',async()=>{
   const f=fixture({unexpectedAt:q,unexpectedResult:wrong});
   await assert.rejects(f.reserve(key,expiry));
   assert.equal(f.calls.some(([sql])=>sql==='COMMIT'),false);
   if(name!=='reservation')assert.equal(f.calls.some(([sql])=>sql.startsWith('SELECT')),false);
   assert.equal(f.calls.at(-1)[0],'ROLLBACK');
   assert.equal(f.released,true);
 });
}
test('ROLLBACK command tag on attempted COMMIT is never accepted',async()=>{
 const f=fixture({unexpectedAt:'COMMIT',unexpectedResult:{command:'ROLLBACK'}});
 await assert.rejects(f.reserve(key,expiry),/replay_commit_unconfirmed/);
 assert.equal(f.released,true);
});

import {createServerBoundWorkVerifier,createConfiguredChallengeResolver} from '../../services/agent-work-covenant-2047/server-bound-work-verifier.mjs';
import {compileContract,evaluateContract} from '../../services/agent-work-covenant-2047/core.mjs';
import {CHALLENGE_SCHEMA,signingMessage} from '../../services/agent-work-covenant-2047/challenge_guard.mjs';
async function boundaryFixture({failCommit=false}={}){
 const compiled=await compileContract({task:{title:'Synthetic boundary',id:'task-1'},criteria:[{id:'exists',type:'artifact_exists',artifact:'report.txt'}]});
 const submission={artifacts:[{name:'report.txt',content:'synthetic'}]};
 const proof=await evaluateContract({...compiled,submission});
 const pair=await crypto.subtle.generateKey({name:'Ed25519'},true,['sign','verify']);
 const now=Math.floor(Date.now()/1000)*1000;
 const iso=t=>new Date(t).toISOString().replace('.000Z','Z');
 const envelope={schema:CHALLENGE_SCHEMA,audience:'synthetic.example',task_id:'task-1',contract_id:compiled.contract_id,proof_id:proof.proof_id,nonce:'AbCdEfGhIjKlMnOpQrStUv01234567',issued_at:iso(now-1000),expires_at:iso(now+120000)};
 const sign=async e=>Buffer.from(await crypto.subtle.sign('Ed25519',pair.privateKey,new TextEncoder().encode(signingMessage(e)))).toString('base64url');
 const body={...compiled,submission,envelope,signature_b64url:await sign(envelope)};
 const request={contract:body.contract,contract_id:body.contract_id,submission,envelope,signature_b64url:body.signature_b64url};
 const context={user_id:'synthetic-user',contract_id:compiled.contract_id,audience:envelope.audience,task_id:envelope.task_id,nonce:envelope.nonce,issued_at:envelope.issued_at,expires_at:envelope.expires_at,public_key_b64url:Buffer.from(await crypto.subtle.exportKey('raw',pair.publicKey)).toString('base64url')};
 const claims=new Set();let connects=0;let destroyed=false;
 const pool={async connect(){connects++;let pending;
  return {async query(q,p){if(q.startsWith('SELECT')){if(claims.has(p[0]))return {command:'SELECT',rows:[{reserved:false}]};pending=p[0];return {command:'SELECT',rows:[{reserved:true}]};}
   if(q==='COMMIT'){if(failCommit)throw Error('synthetic commit failure');if(pending)claims.add(pending);pending=undefined;}
   if(q==='ROLLBACK')pending=undefined;return {command:q.startsWith('SET LOCAL')?'SET':q};},release(d){destroyed=d;}};
 }};
 const verify=createServerBoundWorkVerifier({pool,resolveContext:async()=>context});
 return {verify,request,context,pool,claims,get connects(){return connects},get destroyed(){return destroyed}};
}
test('server boundary accepts registered proof and rejects repeat through adapter',async()=>{
 const f=await boundaryFixture();const receipt=await f.verify('synthetic-user',f.request);
 assert.equal(receipt.status,'single_use_proof_reference_accepted');assert.equal(receipt.payment_verified,false);
 await assert.rejects(f.verify('synthetic-user',f.request),/replay_detected_or_store_unavailable/);assert.equal(f.claims.size,1);
});
test('server boundary rejects principal substitution before database access',async()=>{
 const f=await boundaryFixture();await assert.rejects(f.verify('another-user',f.request),/registered_challenge_required/);assert.equal(f.connects,0);
});
test('server boundary rejects client trust overrides before database access',async()=>{
 const f=await boundaryFixture();
 for(const [key,value] of [['trusted_public_key_b64url','x'],['expected_nonce','x'],['now_ms',0],['reserveReplayKey',true],['authenticatedUserId','synthetic-user']]){
 await assert.rejects(f.verify('synthetic-user',{...f.request,[key]:value}),/invalid_work_request/);}
 assert.equal(f.connects,0);
});
test('server boundary requires independently registered contract and nonce',async()=>{
 const f=await boundaryFixture();f.context.contract_id='f'.repeat(64);
 await assert.rejects(f.verify('synthetic-user',f.request),/registered_challenge_required/);
 f.context.contract_id=f.request.contract_id;f.context.nonce='z'.repeat(32);
 await assert.rejects(f.verify('synthetic-user',f.request),/registered_challenge_required/);assert.equal(f.connects,0);
});
test('server boundary rejects forged signature before database access',async()=>{
 const f=await boundaryFixture();await assert.rejects(f.verify('synthetic-user',{...f.request,signature_b64url:Buffer.alloc(64).toString('base64url')}),/invalid_challenge_signature/);assert.equal(f.connects,0);
});
test('server boundary fails closed on ambiguous database commit',async()=>{
 const f=await boundaryFixture({failCommit:true});await assert.rejects(f.verify('synthetic-user',f.request),/replay_store_unavailable/);assert.equal(f.destroyed,true);assert.equal(f.claims.size,0);
});
test('server boundary requires both authentication and registry',async()=>{
 const f=await boundaryFixture();await assert.rejects(f.verify('',f.request),/authenticated_principal_required/);
 const v=createServerBoundWorkVerifier({pool:f.pool,resolveContext:async()=>null});
 await assert.rejects(v('synthetic-user',f.request),/registered_challenge_required/);assert.equal(f.connects,0);
});

test('configured server registry accepts registered signed request only for assigned principal',async()=>{
 const f=await boundaryFixture();
 const resolve=createConfiguredChallengeResolver(JSON.stringify([f.context]));
 const verify=createServerBoundWorkVerifier({pool:f.pool,resolveContext:resolve});
 await assert.rejects(verify('another-user',f.request),/registered_challenge_required/);
 assert.equal(f.connects,0);
 const receipt=await verify('synthetic-user',f.request);assert.equal(receipt.status,'single_use_proof_reference_accepted');
 await assert.rejects(verify('synthetic-user',f.request),/replay_detected_or_store_unavailable/);
});
test('server registry is bounded, detached and rejects duplicate nonce',async()=>{
 const f=await boundaryFixture();const c={...f.context};
 const resolve=createConfiguredChallengeResolver(JSON.stringify([c]));
 c.user_id='other';const returned=await resolve('synthetic-user',c.nonce);returned.user_id='other';
 assert.equal((await resolve('synthetic-user',c.nonce)).user_id,'synthetic-user');
 assert.equal(await resolve('other',c.nonce),null);
 assert.throws(()=>createConfiguredChallengeResolver(JSON.stringify([f.context,{...f.context,user_id:'other'}])),/duplicate_trusted_nonce/);
 for(const x of ['{}','[]','not-json',JSON.stringify([{...f.context,user_metadata:true}]),JSON.stringify(Array(101).fill(f.context))])
  assert.throws(()=>createConfiguredChallengeResolver(x));
});
test('registry rejects expired context and verifier binds exact registered validity window',async()=>{
 const f=await boundaryFixture();
 const c={...f.context,issued_at:'2026-01-01T00:00:00Z',expires_at:'2026-01-01T00:05:00Z'};
 const resolve=createConfiguredChallengeResolver(JSON.stringify([c]));
 assert.equal(await resolve(c.user_id,c.nonce),null);
 f.context.expires_at=new Date(Date.parse(f.context.expires_at)+1000).toISOString().replace('.000Z','Z');
 await assert.rejects(f.verify('synthetic-user',f.request),/registered_challenge_required/);
 assert.equal(f.connects,0);
});

import {createPostgresChallengeResolver} from '../../services/agent-work-covenant-2047/server-bound-work-verifier.mjs';
test('persistent resolver uses parameters and rechecks identity and active context',async()=>{
 const f=await boundaryFixture();let calls=0;
 const resolver=createPostgresChallengeResolver({async query(q,p){
  calls++;assert.match(q,/user_id=\$1 AND nonce=\$2/);assert.match(q,/revoked_at IS NULL/);
  assert.deepEqual(p,[f.context.user_id,f.context.nonce]);return {command:'SELECT',rows:[f.context]};
 }});
 assert.equal(await resolver("wrong' OR 1=1",f.context.nonce),null);
 assert.equal(calls,0);
 assert.deepEqual(await resolver(f.context.user_id,f.context.nonce),f.context);
 assert.equal(calls,1);
});
test('persistent resolver fails closed on malformed, mismatched or unavailable registry',async()=>{
 const f=await boundaryFixture();
 for(const result of [{command:'UPDATE',rows:[f.context]},{command:'SELECT',rows:[f.context,f.context]},{command:'SELECT',rows:[{...f.context,user_id:'other'}]}]){
 const r=createPostgresChallengeResolver({query:async()=>result});
 await assert.rejects(r(f.context.user_id,f.context.nonce),/invalid_registry_response/);}
 const offline=createPostgresChallengeResolver({query:async()=>{throw Error('offline')}});
 await assert.rejects(offline(f.context.user_id,f.context.nonce),/offline/);
 const empty=createPostgresChallengeResolver({query:async()=>({command:'SELECT',rows:[]})});
 assert.equal(await empty(f.context.user_id,f.context.nonce),null);
});

import {createAtomicPostgresWorkVerifier} from '../../services/agent-work-covenant-2047/server-bound-work-verifier.mjs';
test('atomic verifier rechecks registered context after lock, denies revocation without reserving',async()=>{
 const f=await boundaryFixture();const calls=[];let destroyed;
 const client={async query(q,p){calls.push(q);if(q.includes('pg_advisory_xact_lock'))return {command:'SELECT',rows:[{locked:''}]};
 if(q.includes('registered_challenges'))return {command:'SELECT',rows:[]};
 return {command:q.startsWith('BEGIN')?'BEGIN':q.startsWith('SET')?'SET':q};},release(d){destroyed=d}};
 const pool={query:async()=>({command:'SELECT',rows:[f.context]}),connect:async()=>client};
 await assert.rejects(createAtomicPostgresWorkVerifier(pool)(f.context.user_id,f.request),/replay_store_unavailable/);
 assert.ok(calls.findIndex(q=>q.includes('pg_advisory_xact_lock'))<calls.findIndex(q=>q.includes('registered_challenges')));
 assert.equal(calls.some(q=>q.includes('ae_replay_private.reserve')),false);
 assert.equal(calls.at(-1),'ROLLBACK');assert.equal(destroyed,true);
});

import {createSupabaseAuthenticatedWorkVerifier} from '../../services/agent-work-covenant-2047/server-bound-work-verifier.mjs';
async function authBoundaryFixture(){
 const f=await boundaryFixture();
 const userId='11111111-1111-4111-8111-111111111111',sessionId='22222222-2222-4222-8222-222222222222';
 const issuer='https://synthetic.supabase.co/auth/v1',token='synthetic.token.fixture';
 const context={...f.context,user_id:userId};
 const c={iss:issuer,aud:'authenticated',role:'authenticated',sub:userId,session_id:sessionId,exp:Math.floor(Date.now()/1000)+120};
 const u={id:userId,role:'authenticated',is_anonymous:false,app_metadata:{ae_rebuild_preview:true},user_metadata:{}};
 let active=true,bound=true,reads=0,authCalls=0,commits=0,claims=0,released;
 const auth={async getClaims(t){assert.equal(t,token);return {data:{claims:{...c}}}},async getUser(t){assert.equal(t,token);authCalls++;return {data:{user:structuredClone(u)}}}};
 const client={async query(q,p){
  if(q.includes('pg_advisory_xact_lock'))return {command:'SELECT',rows:[{locked:''}]};
  if(q.includes('session_id=$3::uuid')){assert.deepEqual(p,[context.nonce,userId,sessionId]);return {command:'SELECT',rows:[{bound}]}}
  if(q.includes('registered_challenges'))return {command:'SELECT',rows:[context]};
  if(q.includes('ae_reservation_private.reserve')){claims++;return {command:'SELECT',rows:[{reserved:true}]}}
  if(q.includes('ae_replay_private.reserve'))throw Error('legacy_reserve_forbidden');
  if(q==='COMMIT')commits++;
  return {command:q.startsWith('BEGIN')?'BEGIN':q.startsWith('SET')?'SET':q};
 },release(d){released=d}};
 const pool={async query(){reads++;return {command:'SELECT',rows:[context]}},connect:async()=>client};
 const sessionActive=async identity=>{assert.equal(identity.userId,userId);assert.equal(identity.sessionId,sessionId);return active};
 const verify=createSupabaseAuthenticatedWorkVerifier({auth,pool,issuer,sessionActive});
 return {verify,token,request:f.request,c,u,pool,auth,issuer,sessionActive,setActive:x=>{active=x},setBound:x=>{bound=x},get reads(){return reads},get authCalls(){return authCalls},get claims(){return claims},get commits(){return commits},get released(){return released}};
}
test('Supabase boundary gets verified identity and checks active session twice',async()=>{
 const f=await authBoundaryFixture();const receipt=await f.verify(f.token,f.request);
 assert.equal(receipt.status,'single_use_proof_reference_accepted');assert.equal(f.authCalls,2);assert.equal(f.claims,1);assert.equal(f.commits,1);assert.equal(f.released,false);
});
test('Supabase boundary refuses wrong issuer, subject, missing session and user metadata grant',async()=>{
 for(const kind of ['issuer','subject','session','metadata','anonymous','expired']){
  const f=await authBoundaryFixture();
  if(kind==='issuer')f.c.iss='https://elsewhere.supabase.co/auth/v1';
  if(kind==='subject')f.u.id='33333333-3333-4333-8333-333333333333';
  if(kind==='session')delete f.c.session_id;
  if(kind==='metadata'){f.u.app_metadata={};f.u.user_metadata={ae_rebuild_preview:true}}
  if(kind==='anonymous')f.u.is_anonymous=true;
  if(kind==='expired')f.c.exp=1;
  await assert.rejects(f.verify(f.token,f.request));assert.equal(f.reads,0);assert.equal(f.claims,0);
 }
});
test('Supabase boundary denies revoked session before lookup and during final transaction',async()=>{
 const f=await authBoundaryFixture();f.setActive(false);
 await assert.rejects(f.verify(f.token,f.request),/active_session_required/);assert.equal(f.reads,0);
 const g=await authBoundaryFixture();let checks=0;
 const verify=createSupabaseAuthenticatedWorkVerifier({auth:g.auth,pool:g.pool,issuer:g.issuer,sessionActive:async()=>++checks===1});
 await assert.rejects(verify(g.token,g.request),/replay_store_unavailable/);
 assert.equal(checks,2);assert.equal(g.claims,0);assert.equal(g.commits,0);assert.equal(g.released,true);
});
test('Supabase boundary normalizes user endpoint rejection only for a confirmed inactive session',async()=>{
 for(const kind of ['inactive','active','unknown','checker_unavailable']){
  const f=await authBoundaryFixture();let checks=0;
  const auth={...f.auth,async getUser(){return {data:{user:null},error:{code:'session_not_found'}}}};
  const verify=createSupabaseAuthenticatedWorkVerifier({auth,pool:f.pool,issuer:f.issuer,sessionActive:async identity=>{
   checks++;assert.equal(identity.sessionId,f.c.session_id);
   if(kind==='checker_unavailable')throw Error('session_store_offline');
   return kind==='unknown'?null:kind==='active';
  }});
  await assert.rejects(verify(f.token,f.request),{message:kind==='inactive'?'active_session_required':'server_grant_required'});
  assert.equal(checks,1);assert.equal(f.reads,0);assert.equal(f.claims,0);
 }
});
test('Supabase boundary requires trusted session checker and pinned issuer',async()=>{
 const f=await authBoundaryFixture();
 assert.throws(()=>createSupabaseAuthenticatedWorkVerifier({auth:f.auth,pool:f.pool,issuer:f.issuer}),/trusted_auth_and_session_checker_required/);
 assert.throws(()=>createSupabaseAuthenticatedWorkVerifier({auth:f.auth,pool:f.pool,issuer:'https://untrusted.example',sessionActive:f.sessionActive}),/invalid_pinned_issuer/);
});

import {createPostgresSessionChecker,createTrustedChallengeRegistrar} from '../../services/agent-work-covenant-2047/server-bound-work-verifier.mjs';
test('session checker uses only pinned user and session parameters',async()=>{
 const userId='11111111-1111-4111-8111-111111111111',sessionId='22222222-2222-4222-8222-222222222222';
 let calls=0;const check=createPostgresSessionChecker({async query(q,p){calls++;assert.equal(q,'SELECT ae_session_private.session_active($1::uuid,$2::uuid) AS active');assert.deepEqual(p,[sessionId,userId]);return {command:'SELECT',rows:[{active:true}]}}});
 const identity={userId,sessionId,expiresAt:Math.floor(Date.now()/1000)+120};
 assert.equal(await check(identity),true);assert.equal(await check({...identity,sessionId:'bad'}),false);assert.equal(await check({...identity,expiresAt:1}),false);assert.equal(calls,1);
 const absent=createPostgresSessionChecker({query:async()=>({command:'SELECT',rows:[{active:false}]})});
 assert.equal(await absent(identity),false);
 const bad=createPostgresSessionChecker({query:async()=>({command:'SELECT',rows:[{active:'true'}]})});
 await assert.rejects(bad(identity),/invalid_session_check_response/);
});
test('trusted registrar denies wrong identity, revoked session and unconfirmed writes',async()=>{
 const f=await boundaryFixture(),userId='11111111-1111-4111-8111-111111111111',sessionId='22222222-2222-4222-8222-222222222222';
 const identity={userId,sessionId,expiresAt:Math.floor(Date.now()/1000)+180};
 const c={...f.context,user_id:userId};let calls=0,active=true,confirmed=true;
 const register=createTrustedChallengeRegistrar({sessionActive:async()=>active,issuerPool:{async query(q,p){
  calls++;assert.match(q,/VALUES \(\$1,\$2,\$3,\$4,\$5,\$6,\$7::timestamptz,\$8::timestamptz,\$9::uuid\)/);
  assert.deepEqual(p,[c.user_id,c.contract_id,c.audience,c.task_id,c.nonce,c.public_key_b64url,c.issued_at,c.expires_at,sessionId]);return {command:'INSERT',rowCount:confirmed?1:0};
 }}});
 await assert.rejects(register(identity,{...c,user_id:'other'}),/approved_assignment_required/);
 active=false;await assert.rejects(register(identity,c),/active_session_required/);assert.equal(calls,0);
 active=true;assert.equal((await register(identity,c)).registered,true);
 confirmed=false;await assert.rejects(register(identity,c),/registry_insert_unconfirmed/);
});

test('Auth verifier refuses context registered to another session before reservation',async()=>{
 const f=await authBoundaryFixture();f.setBound(false);
 await assert.rejects(f.verify(f.token,f.request),/replay_store_unavailable/);
 assert.equal(f.claims,0);assert.equal(f.commits,0);assert.equal(f.released,true);
});

import {createSupabaseChallengeIssuer} from '../../services/agent-work-covenant-2047/server-bound-work-verifier.mjs';
test('trusted issuance selects approved assignment by verified user/session and generates server nonce',async()=>{
 const f=await authBoundaryFixture(),b=await boundaryFixture();
 const {contract_id,audience,task_id,public_key_b64url}=b.context;
 let writes=0;const seen=new Set();
 const issue=createSupabaseChallengeIssuer({auth:f.auth,issuer:f.issuer,sessionActive:f.sessionActive,
 resolveAssignment:async(identity,id)=>{assert.equal(identity.userId,f.c.sub);assert.equal(identity.sessionId,f.c.session_id);assert.equal(id,'approved-id');return {contract_id,audience,task_id,public_key_b64url}},
 issuerPool:{async query(q,p){writes++;assert.equal(p[0],f.c.sub);assert.equal(p[8],f.c.session_id);assert.match(p[4],/^[a-f0-9]{32}$/);assert.ok(!seen.has(p[4]));seen.add(p[4]);assert.ok(Date.parse(p[7])<=f.c.exp*1000);return {command:'INSERT',rowCount:1}}}});
 const a=await issue(f.token,'approved-id'),c=await issue(f.token,'approved-id');
 assert.notEqual(a.nonce,c.nonce);assert.equal(a.registered,true);assert.equal(writes,2);assert.equal(Object.hasOwn(a,'session_id'),false);
});
test('trusted issuance rejects caller objects, missing assignment, changed grant and expired sessions without writes',async()=>{
 const f=await authBoundaryFixture(),b=await boundaryFixture();const {contract_id,audience,task_id,public_key_b64url}=b.context;
 let writes=0,resolve=0,mode='missing';
 const issue=createSupabaseChallengeIssuer({auth:f.auth,issuer:f.issuer,sessionActive:f.sessionActive,
 resolveAssignment:async()=>{resolve++;if(mode==='missing')return null;if(mode==='revoked')f.setActive(false);if(mode==='grant')f.u.app_metadata={};return {contract_id,audience,task_id,public_key_b64url}},
 issuerPool:{async query(){writes++;return {command:'INSERT',rowCount:1}}}});
 await assert.rejects(issue(f.token,{contract_id}),/invalid_assignment_id/);assert.equal(resolve,0);
 await assert.rejects(issue(f.token,'missing'),/approved_assignment_required/);
 mode='revoked';await assert.rejects(issue(f.token,'approved'),/active_session_required/);
 f.setActive(true);mode='grant';await assert.rejects(issue(f.token,'approved'),/server_grant_required/);
 f.u.app_metadata={ae_rebuild_preview:true};mode='ok';f.c.exp=Math.floor(Date.now()/1000)+5;
 await assert.rejects(issue(f.token,'approved'),/insufficient_session_lifetime/);
 assert.equal(writes,0);
});
test('verified identity rejects array-shaped UUID claims',async()=>{
 const f=await authBoundaryFixture();f.c.sub=[f.c.sub];await assert.rejects(f.verify(f.token,f.request),/invalid_verified_claims/);assert.equal(f.reads,0);
});

test('private session oracle failure does not fall back to direct Auth reads',async()=>{
 const identity={userId:'11111111-1111-4111-8111-111111111111',sessionId:'22222222-2222-4222-8222-222222222222',expiresAt:Math.floor(Date.now()/1000)+120};
 let calls=0;const check=createPostgresSessionChecker({async query(q){calls++;assert.match(q,/ae_session_private.session_active/);throw Error('oracle unavailable')}});
 await assert.rejects(check(identity),/oracle unavailable/);assert.equal(calls,1);
});

import {createConfiguredAssignmentResolver,createClosedStagingWorkService} from '../../services/agent-work-covenant-2047/server-bound-work-verifier.mjs';
test('trusted assignment config pins identity and session, bounded window and unique selector',async()=>{
 const f=await authBoundaryFixture(),b=await boundaryFixture();
 const now=Math.floor(Date.now()/1000)*1000,iso=x=>new Date(x).toISOString().replace('.000Z','Z');
 const entry={assignment_id:'approved-ci',user_id:f.c.sub,session_id:f.c.session_id,
  contract_id:b.context.contract_id,audience:b.context.audience,task_id:b.context.task_id,public_key_b64url:b.context.public_key_b64url,
  issued_at:iso(now-1000),expires_at:iso(now+240000)};
 const identity={userId:f.c.sub,sessionId:f.c.session_id,expiresAt:f.c.exp};
 const resolve=createConfiguredAssignmentResolver(JSON.stringify([entry]));
 assert.deepEqual(await resolve(identity,'approved-ci'),{contract_id:entry.contract_id,audience:entry.audience,task_id:entry.task_id,public_key_b64url:entry.public_key_b64url});
 assert.equal(await resolve({...identity,sessionId:'33333333-3333-4333-8333-333333333333'},'approved-ci'),null);
 assert.equal(await resolve({...identity,userId:'33333333-3333-4333-8333-333333333333'},'approved-ci'),null);
 assert.equal(await resolve(identity,'unknown'),null);
 assert.equal(await createConfiguredAssignmentResolver('[]')(identity,'approved-ci'),null);
 assert.equal(await createConfiguredAssignmentResolver(JSON.stringify([{...entry,expires_at:iso(now+60000)}]))(identity,'approved-ci'),null);
 for(const x of [[entry,entry],[{...entry,session_id:'invalid'}],[{...entry,unexpected:true}]])assert.throws(()=>createConfiguredAssignmentResolver(JSON.stringify(x)),/invalid_assignment_config/);
 assert.throws(()=>createClosedStagingWorkService({sessionPool:f.pool,issuerPool:f.pool,verifierPool:f.pool}),/separate_runtime_pools_required/);
});
test('issuer refuses an assignment withdrawn during reauthentication',async()=>{
 const f=await authBoundaryFixture(),b=await boundaryFixture();const {contract_id,audience,task_id,public_key_b64url}=b.context;
 let reads=0,writes=0;
 const issue=createSupabaseChallengeIssuer({auth:f.auth,issuer:f.issuer,sessionActive:f.sessionActive,
 resolveAssignment:async()=>++reads===1?{contract_id,audience,task_id,public_key_b64url}:null,
 issuerPool:{async query(){writes++;return {command:'INSERT',rowCount:1}}}});
 await assert.rejects(issue(f.token,'approved'),/assignment_changed/);assert.equal(writes,0);
});

test('authenticated verifier never falls back to legacy ledger reserve when function-only route unavailable',async()=>{
 const f=await authBoundaryFixture();let attempted=0;
 const connect=f.pool.connect;
 f.pool.connect=async()=>{const client=await connect();const query=client.query.bind(client);client.query=async(q,p)=>{
 if(q.includes('ae_reservation_private.reserve')){attempted++;throw Error('unavailable')}
 if(q.includes('ae_replay_private.reserve'))throw Error('unexpected fallback');
 return query(q,p);
 };return client};
 await assert.rejects(f.verify(f.token,f.request),/replay_store_unavailable/);
 assert.equal(attempted,1);assert.equal(f.claims,0);assert.equal(f.commits,0);assert.equal(f.released,true);
});

import {assertClosedStagingRuntimePools} from '../../services/agent-work-covenant-2047/server-bound-work-verifier.mjs';
test('runtime startup verifies independently authenticated identities and scope before service construction',async()=>{
 const expectedLogins={checker:'session_app_ci',issuer:'issuer_app_ci',verifier:'verifier_app_ci'};
 const flags={identity_ok:true,groups_ok:true,sensitive_tables_denied:true,interface_ok:true};
 const seen=[];
 const pool=()=>({async query(q,p){assert.match(q,/current_user=session_user/);assert.match(q,/pg_catalog.pg_has_role/);seen.push(p);return {command:'SELECT',rows:[{...flags}]}}});
 const options={sessionPool:pool(),issuerPool:pool(),verifierPool:pool(),expectedLogins};
 assert.equal(await assertClosedStagingRuntimePools(options),true);
 assert.deepEqual(seen,[[expectedLogins.checker,['ae_session_checker'],'checker'],[expectedLogins.issuer,['ae_challenge_issuer'],'issuer'],[expectedLogins.verifier,['ae_challenge_reader','ae_reservation_caller'],'verifier']]);
 for(const flag of Object.keys(flags)){
  await assert.rejects(assertClosedStagingRuntimePools({...options,issuerPool:{query:async()=>({command:'SELECT',rows:[{...flags,[flag]:false}]})}}),/runtime_privilege_check_failed:issuer/);
 }
 await assert.rejects(assertClosedStagingRuntimePools({...options,expectedLogins:{...expectedLogins,issuer:expectedLogins.checker}}),/invalid_runtime_login_config/);
});

import {runClosedStagingAcceptance} from '../../services/agent-work-covenant-2047/closed-staging-acceptance.mjs';
test('acceptance runner requires isolated scope and independently observes one claim across fresh service instances',async()=>{
 let count=0,loggedOut=false,opens=0,closes=0;
 const readManifest=async()=>({claim_count:count,digest_hex:String(count).repeat(64)});
 const service={async issue(t){if(loggedOut)throw Error('active_session_required');if(t==='other')throw Error('approved_assignment_required');return {registered:true}},async verify(t){if(loggedOut)throw Error('active_session_required');if(t==='other')throw Error('replay_store_unavailable');if(count)throw Error('replay_detected_or_store_unavailable');count++;return {status:'single_use_proof_reference_accepted',payment_verified:false}}};
 const o={scope:'isolated-rebuild-synthetic-only',openService:async()=>{opens++;return {service,close:async()=>{closes++}}},readManifest,primaryToken:'primary',otherToken:'other',assignmentId:'fixture',buildSignedBody:async()=>({}),signOutPrimary:async()=>{loggedOut=true;return true}};
 await assert.rejects(runClosedStagingAcceptance({...o,scope:'production'}),/isolated_scope_required/);assert.equal(opens,0);
 const r=await runClosedStagingAcceptance(o);assert.equal(r.claim_delta,1);assert.equal(opens,4);assert.equal(closes,4);assert.equal(r.dependency_provenance,'operator_must_verify');
});
test('acceptance runner fails closed on a missing denied assignment and closes its runtime',async()=>{
 let closed=0;
 await assert.rejects(runClosedStagingAcceptance({scope:'isolated-rebuild-synthetic-only',primaryToken:'a',otherToken:'b',assignmentId:'x',
 openService:async()=>({service:{issue:async()=>({registered:true}),verify:async()=>({})},close:async()=>{closed++}}),
 readManifest:async()=>({claim_count:0,digest_hex:'0'.repeat(64)}),buildSignedBody:async()=>({}),signOutPrimary:async()=>true}),/unexpected_acceptance/);
 assert.equal(closed,1);
});

import {createSyntheticClosedStagingHandler,createCheckedClosedStagingHttpHandler} from '../../services/agent-work-covenant-2047/closed-staging-http.mjs';
const httpScope='isolated-rebuild-synthetic-only',httpRoot='https://example.invalid/v1/closed-staging';
const httpToken='aaa.bbb.ccc';
const httpBody={contract:{},contract_id:'c'.repeat(64),submission:{},envelope:{},signature_b64url:'synthetic'};
function httpFixture(overrides={}){
 const calls=[];
 const service={async issue(token,id){calls.push(['issue',token,id]);return {registered:true,nonce:'n',expires_at:'expiry',contract_id:'contract',audience:'audience',task_id:'task',issued_at:'issued',private:'never-return'}},
 async verify(token,body){calls.push(['verify',token,body]);return {status:'single_use_proof_reference_accepted',proof_id:'a'.repeat(64),contract_id:'c'.repeat(64),signature_valid:true,technical_checks_passed:true,signer_identity_verified:false,buyer_acceptance_verified:false,execution_independently_verified:false,payment_verified:false,onchain_settlement_verified:false,replay_key:'never-return'}},...overrides};
 return {calls,handler:createSyntheticClosedStagingHandler({scope:httpScope,service})};
}
function httpReq(path,body,options={}){
 return new Request(httpRoot+path,{method:'POST',headers:{authorization:'Bearer '+httpToken,'content-type':'application/json'},body:typeof body==='string'?body:JSON.stringify(body),...options});
}
test('closed HTTP adapter requires isolated scope before any startup checks',async()=>{
 assert.throws(()=>createSyntheticClosedStagingHandler({scope:'production'}),/isolated_scope_required/);
 await assert.rejects(createCheckedClosedStagingHttpHandler({scope:'production'}),/isolated_scope_required/);
 await assert.rejects(createCheckedClosedStagingHttpHandler({scope:httpScope}),/invalid_runtime_login_config/);
});
test('closed HTTP issue forwards only bearer and assignment selector',async()=>{
 const f=httpFixture(),r=await f.handler(httpReq('/issue',{assignment_id:'approved'})),j=await r.json();
 assert.equal(r.status,200);assert.deepEqual(f.calls,[['issue',httpToken,'approved']]);assert.equal(j.result.registered,true);
 assert.equal('private' in j.result,false);assert.equal(r.headers.get('cache-control'),'no-store');assert.equal(r.headers.has('access-control-allow-origin'),false);
});
test('closed HTTP verify excludes internal replay key and preserves negative claims',async()=>{
 const f=httpFixture(),r=await f.handler(httpReq('/verify',httpBody)),j=await r.json();
 assert.equal(r.status,200);assert.deepEqual(f.calls,[['verify',httpToken,httpBody]]);assert.equal(j.result.payment_verified,false);assert.equal('replay_key' in j.result,false);
});
test('closed HTTP denies untrusted identity and extra fields',async()=>{
 const f=httpFixture();
 for(const [route,body] of [['/issue',{assignment_id:'ok',user_id:'forged'}],['/verify',{...httpBody,user_id:'forged'}],['/issue',{assignment_id:'bad/slash'}]]){
  assert.equal((await f.handler(httpReq(route,body))).status,400)
 }
 assert.equal(f.calls.length,0);
});
test('closed HTTP rejects duplicate decoded JSON keys at any depth',async()=>{
 const f=httpFixture();
 for(const body of ['{"assignment_id":"first","assignment_id":"second"}','{"assignment_id":"first","assignment_\\u0069d":"second"}','{"contract":{"x":1,"x":2},"contract_id":"c","submission":{},"envelope":{},"signature_b64url":"s"}']){
  const path=body.includes('contract')?'/verify':'/issue';assert.equal((await f.handler(httpReq(path,body))).status,400);
 }
 assert.equal(f.calls.length,0);
});
test('closed HTTP denies missing or combined bearer headers before service',async()=>{
 const f=httpFixture();
 for(const authorization of ['', 'Bearer aaa.bbb.ccc, Bearer ddd.eee.fff','Basic abc']){
  assert.equal((await f.handler(httpReq('/issue',{assignment_id:'ok'},{headers:{authorization,'content-type':'application/json'}}))).status,401);
 }
 assert.equal(f.calls.length,0);
});
test('closed HTTP allows only exact POST routes, no query or CORS preflight',async()=>{
 const f=httpFixture();
 assert.equal((await f.handler(httpReq('/issue?token=secret',{assignment_id:'ok'}))).status,404);
 assert.equal((await f.handler(httpReq('/other',{}))).status,404);
 assert.equal((await f.handler(new Request(httpRoot+'/issue',{method:'OPTIONS'}))).status,405);
 assert.equal(f.calls.length,0);
});
test('closed HTTP enforces type, encoded-body denial and actual byte cap',async()=>{
 const f=httpFixture(),headers={authorization:'Bearer '+httpToken,'content-type':'application/json'};
 assert.equal((await f.handler(httpReq('/issue',{}, {headers:{...headers,'content-type':'text/plain'}}))).status,415);
 assert.equal((await f.handler(httpReq('/issue',{}, {headers:{...headers,'content-encoding':'gzip'}}))).status,415);
 assert.equal((await f.handler(httpReq('/issue',{assignment_id:'ok'}, {headers:{...headers,'content-length':'20000'}}))).status,413);
 assert.equal((await f.handler(httpReq('/issue',' '.repeat(16385),{headers}))).status,413);
 assert.equal((await f.handler(httpReq('/issue',{assignment_id:'ok'}, {headers:{...headers,'content-length':'1'}}))).status,400);
 assert.equal(f.calls.length,0);
});
test('closed HTTP denies malformed UTF-8 and nonobject JSON',async()=>{
 const f=httpFixture();
 const malformed=new Request(httpRoot+'/issue',{method:'POST',headers:{authorization:'Bearer '+httpToken,'content-type':'application/json'},body:new Uint8Array([255])});
 assert.equal((await f.handler(malformed)).status,400);
 assert.equal((await f.handler(httpReq('/issue','[]'))).status,400);
 assert.equal(f.calls.length,0);
});
test('closed HTTP does not leak provider errors or accept unconfirmed receipts',async()=>{
 const f=httpFixture({issue:async()=>{throw Error('database secret redacted')}});
 const r=await f.handler(httpReq('/issue',{assignment_id:'ok'}));assert.equal(r.status,503);assert.equal((await r.text()).includes('database secret'),false);
 const bad=httpFixture({verify:async()=>({status:'single_use_proof_reference_accepted',payment_verified:true})});
 assert.equal((await bad.handler(httpReq('/verify',httpBody))).status,503);
});
test('closed HTTP maps known denials without returning provider details',async()=>{
 for(const [code,status] of [['active_session_required',403],['replay_detected_or_store_unavailable',409],['invalid_challenge_signature',400]]){
  const f=httpFixture({verify:async()=>{throw Error(code)}}),r=await f.handler(httpReq('/verify',httpBody));
  assert.equal(r.status,status);assert.equal((await r.text()).includes(code),false);
 }
});

test('closed HTTP cancels stalled body at absolute deadline without service calls',async()=>{
 let cancelled=false,calls=0;
 const stream=new ReadableStream({start(c){c.enqueue(new TextEncoder().encode('{"assignment_id":'))},cancel(){cancelled=true}});
 const handler=createSyntheticClosedStagingHandler({scope:httpScope,bodyReadTimeoutMs:25,service:{issue(){calls++},verify(){calls++}}});
 const req=httpReq('/issue','',{body:stream,duplex:'half'});
 const r=await handler(req);
 assert.equal(r.status,408);assert.equal(cancelled,true);assert.equal(calls,0);
});
test('closed HTTP cancels pending body on client abort without service calls',async()=>{
 let cancelled=false,calls=0;
 const controller=new AbortController();
 const stream=new ReadableStream({cancel(){cancelled=true}});
 const handler=createSyntheticClosedStagingHandler({scope:httpScope,bodyReadTimeoutMs:1000,service:{issue(){calls++},verify(){calls++}}});
 const pending=handler(httpReq('/issue','',{body:stream,duplex:'half',signal:controller.signal}));
 controller.abort();
 assert.equal((await pending).status,400);assert.equal(cancelled,true);assert.equal(calls,0);
});
test('closed HTTP rejects invalid body deadline configuration',()=>{
 for(const n of [0,-1,30001,1.5,Infinity,'25'])assert.throws(()=>createSyntheticClosedStagingHandler({scope:httpScope,bodyReadTimeoutMs:n,service:{issue(){},verify(){}}}),/invalid_body_read_timeout/);
});
