// Review-only application boundary. No endpoint, network setup or credentials.
// authenticatedUserId MUST come from verified server authentication, never request JSON.
// resolveContext MUST read an independently registered, authorized challenge for that
// principal and nonce, not derive it from the submitted envelope or client metadata.
// The caller owns a dedicated restricted pool; never substitute an admin connection.
import {CHALLENGE_SCHEMA,normalizeEnvelope,verifyChallengeBoundWork} from './challenge_guard.mjs';
import {createPostgresReplayStore} from './postgres-replay-store.mjs';
const fields=['contract','contract_id','submission','envelope','signature_b64url'];
export function createServerBoundWorkVerifier({pool,resolveContext}={}){
 if(typeof resolveContext!=='function')throw Error('trusted_context_resolver_required');
 const reserveReplayKey=createPostgresReplayStore(pool);
 return bindVerifier(resolveContext,()=>reserveReplayKey);
}
function bindVerifier(resolveContext,reserveForContext){
 return async function verify(authenticatedUserId,body){
  if(typeof authenticatedUserId!=='string'||!authenticatedUserId.trim())throw Error('authenticated_principal_required');
  if(!body||typeof body!=='object'||Array.isArray(body)||Object.keys(body).length!==fields.length||!fields.every(k=>Object.hasOwn(body,k)))throw Error('invalid_work_request');
  const envelope=normalizeEnvelope(body.envelope);
  // Take a snapshot before the asynchronous lookup. HTTP JSON inputs only.
  const input=structuredClone({contract:body.contract,contract_id:body.contract_id,submission:body.submission,envelope,signature_b64url:body.signature_b64url});
  const c=await resolveContext(authenticatedUserId,envelope.nonce);
  if(!c||c.user_id!==authenticatedUserId||c.contract_id!==input.contract_id||
    c.audience!==envelope.audience||c.task_id!==envelope.task_id||c.nonce!==envelope.nonce||
    c.issued_at!==envelope.issued_at||c.expires_at!==envelope.expires_at||
    typeof c.public_key_b64url!=='string')throw Error('registered_challenge_required');
  return verifyChallengeBoundWork({...input,trusted_public_key_b64url:c.public_key_b64url,
    expected_audience:c.audience,expected_task_id:c.task_id,expected_nonce:c.nonce,reserveReplayKey:reserveForContext(Object.freeze({...c}))});
 };
}

// Closed staging registry: provision only from server-owned configuration, never
// request body, client metadata or a caller-supplied signer. Immutable per instance.
// Revocation/reconfiguration requires replacing the instance; not a production registry.
const contextFields=['user_id','contract_id','audience','task_id','nonce','public_key_b64url','issued_at','expires_at'];
export function createConfiguredChallengeResolver(configJson){
 if(typeof configJson!=='string'||configJson.length>65536)throw Error('invalid_trusted_registry');
 let entries;try{entries=JSON.parse(configJson)}catch{throw Error('invalid_trusted_registry')}
 if(!Array.isArray(entries)||entries.length<1||entries.length>100)throw Error('invalid_trusted_registry');
 const records=new Map();
 for(const c of entries){
  if(!c||typeof c!=='object'||Array.isArray(c)||Object.keys(c).length!==contextFields.length||
    !contextFields.every(k=>Object.hasOwn(c,k)&&typeof c[k]==='string')||
    !/^[A-Za-z0-9_-]{1,128}$/.test(c.user_id)||!(/^[A-Za-z0-9_-]{43}$/.test(c.public_key_b64url)))throw Error('invalid_trusted_registry');
  normalizeEnvelope({schema:CHALLENGE_SCHEMA,contract_id:c.contract_id,proof_id:'0'.repeat(64),
   audience:c.audience,task_id:c.task_id,nonce:c.nonce,issued_at:c.issued_at,expires_at:c.expires_at});
  if(records.has(c.nonce))throw Error('duplicate_trusted_nonce');
  records.set(c.nonce,Object.freeze({...c}));
 }
 return async function resolveContext(userId,nonce){
  const c=records.get(nonce);
  const now=Date.now();
  return c&&c.user_id===userId&&Date.parse(c.issued_at)<=now&&now<Date.parse(c.expires_at)?{...c}:null;
 };
}

// Persistent review resolver, using a separate trusted read-only registry pool.
// A lookup is a snapshot, not atomic revocation with replay commit. Quiesce and
// drain in-flight verification before an emergency revocation requiring that guarantee.
export function createPostgresChallengeResolver(registryPool){
 if(!registryPool||typeof registryPool.query!=='function')throw Error('registry_pool_required');
 return async function resolveContext(userId,nonce){
  if(typeof userId!=='string'||!(/^[A-Za-z0-9_-]{1,128}$/.test(userId))||
     typeof nonce!=='string'||!(/^[A-Za-z0-9_-]{22,128}$/.test(nonce)))return null;
  const r=await registryPool.query(
    `SELECT user_id,contract_id,audience,task_id,nonce,public_key_b64url,
      to_char(issued_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS"Z"') AS issued_at,
      to_char(expires_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS"Z"') AS expires_at
      FROM ae_challenge_private.registered_challenges
      WHERE user_id=$1 AND nonce=$2 AND revoked_at IS NULL
        AND issued_at<=statement_timestamp() AND expires_at>statement_timestamp()`,[userId,nonce]);
  if(r?.command!=='SELECT'||!Array.isArray(r.rows)||r.rows.length>1)throw Error('invalid_registry_response');
  if(r.rows.length===0)return null;
  const c=r.rows[0];
  if(!c||c.user_id!==userId||c.nonce!==nonce||!contextFields.every(k=>typeof c[k]==='string'))throw Error('invalid_registry_response');
  return createConfiguredChallengeResolver(JSON.stringify([Object.fromEntries(contextFields.map(k=>[k,c[k]]))]))(userId,nonce);
 };
}

// Review-only atomic reservation. The trusted pool has both restricted reader
// and replay-writer memberships, no registry mutation or ledger administration.
// Every registry revocation must use the migration's nonce-locking trigger.
// The initial lookup is a snapshot; the final lookup under the lock is decisive.
export function createAtomicPostgresWorkVerifier(pool,{authorizeContext,requiredSessionId,functionOnly=false}={}){
 if(requiredSessionId!==undefined&&(typeof requiredSessionId!=='string'||!uuid.test(requiredSessionId)))throw Error('invalid_required_session');
 if(authorizeContext!==undefined&&typeof authorizeContext!=='function')throw Error('invalid_context_authorizer');
 if(!pool||typeof pool.connect!=='function')throw Error('replay_pool_required');
 const resolveContext=createPostgresChallengeResolver(pool);
 return bindVerifier(resolveContext,c=>async(key,expiry)=>{
  const client=await pool.connect();let reusable=false;
  const command=async(q,tag)=>{const r=await client.query(q);if(r?.command!==tag)throw Error('atomic_transaction_unconfirmed')};
  try{
   await command('BEGIN ISOLATION LEVEL READ COMMITTED','BEGIN');
   await command("SET LOCAL statement_timeout = '5s'",'SET');
   await command("SET LOCAL lock_timeout = '3s'",'SET');
   await command("SET LOCAL synchronous_commit = 'on'",'SET');
   const lock=await client.query("SELECT pg_advisory_xact_lock(hashtextextended($1::text, 2047001)) AS locked",[c.nonce]);
   if(lock?.command!=='SELECT'||lock.rows?.length!==1)throw Error('registry_lock_unconfirmed');
   // Separate statement after obtaining the lock: READ COMMITTED sees the
   // latest committed revocation, not the pre-lock snapshot.
   const fresh=await createPostgresChallengeResolver(client)(c.user_id,c.nonce);
   if(!fresh||!contextFields.every(k=>fresh[k]===c[k]))throw Error('registered_challenge_changed');
   if(requiredSessionId!==undefined){
    const binding=await client.query('SELECT EXISTS (SELECT 1 FROM ae_challenge_private.registered_challenges WHERE nonce=$1 AND user_id=$2 AND session_id=$3::uuid AND revoked_at IS NULL) AS bound',[c.nonce,c.user_id,requiredSessionId]);
    if(binding?.command!=='SELECT'||binding.rows?.length!==1||binding.rows[0].bound!==true)throw Error('session_binding_required');
   }
   if(authorizeContext!==undefined&&await authorizeContext(fresh)!==true)throw Error('session_context_not_authorized');
   if(expiry!==c.expires_at||Date.now()>=Date.parse(expiry))throw Error('registered_challenge_expired');
   const r=await client.query(functionOnly?'SELECT ae_reservation_private.reserve($1::text,$2::timestamptz) AS reserved':'SELECT ae_replay_private.reserve($1::text,$2::timestamptz) AS reserved',[key,expiry]);
   if(r?.command!=='SELECT'||r.rows?.length!==1||typeof r.rows[0].reserved!=='boolean')throw Error('invalid_replay_store_response');
   await command('COMMIT','COMMIT');reusable=true;return r.rows[0].reserved;
  }catch(e){try{await client.query('ROLLBACK')}catch{}throw e}
  finally{client.release(!reusable)}
 });
}

// Review-only Supabase SDK boundary. auth must be a server-owned client for the
// exact pinned issuer. getClaims verifies the token; getUser fetches fresh Auth
// user data. sessionActive must independently confirm the actual session exists
// and is eligible, not merely check a JWT or accept caller-supplied identifiers.
// No token/metadata logging, no user-supplied signer or registration endpoint.
// Recheck immediately before reservation; not a cross-system atomic Auth revoke.
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
export function createVerifiedSupabaseIdentityResolver({auth,issuer,sessionActive}={}){
 if(!auth||typeof auth.getClaims!=='function'||typeof auth.getUser!=='function'||typeof sessionActive!=='function')
  throw Error('trusted_auth_and_session_checker_required');
 if(typeof issuer!=='string'||!/^https:\/\/[a-z0-9-]+\.supabase\.co\/auth\/v1$/.test(issuer))throw Error('invalid_pinned_issuer');
 return async function authenticate(token){
  if(typeof token!=='string'||token.length>16384||!(/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(token)))throw Error('invalid_access_token');
  const claimsResult=await auth.getClaims(token);
  const c=claimsResult?.data?.claims;
  if(claimsResult?.error||!c||c.iss!==issuer||
   !(c.aud==='authenticated'||(Array.isArray(c.aud)&&c.aud.includes('authenticated')))||
   c.role!=='authenticated'||typeof c.sub!=='string'||typeof c.session_id!=='string'||!uuid.test(c.sub)||!uuid.test(c.session_id)||
   !Number.isSafeInteger(c.exp)||c.exp<=Math.floor(Date.now()/1000))throw Error('invalid_verified_claims');
  const identity=Object.freeze({userId:c.sub,sessionId:c.session_id,expiresAt:c.exp});
  const result=await auth.getUser(token),u=result?.data?.user;
  if(result?.error||!u){
   // Auth may reject a signed token before the final session lookup after logout.
   // Normalize only when the independent checker confirms that session is inactive.
   let inactive=false;
   try{inactive=(await sessionActive(identity))===false}catch{}
   if(inactive)throw Error('active_session_required');
   throw Error('server_grant_required');
  }
  if(u.id!==identity.userId||u.role!=='authenticated'||u.is_anonymous!==false||
     u.app_metadata?.ae_rebuild_preview!==true)throw Error('server_grant_required');
  if(await sessionActive(identity)!==true||identity.expiresAt<=Math.floor(Date.now()/1000))throw Error('active_session_required');
  return identity;
 };
}
export function createSupabaseAuthenticatedWorkVerifier({auth,pool,issuer,sessionActive}={}){
 const authenticate=createVerifiedSupabaseIdentityResolver({auth,issuer,sessionActive});
 return async function verify(accessToken,body){
  const original=await authenticate(accessToken);
  const verifyAtomic=createAtomicPostgresWorkVerifier(pool,{functionOnly:true,requiredSessionId:original.sessionId,authorizeContext:async context=>{
   const fresh=await authenticate(accessToken);
   return fresh.userId===original.userId&&fresh.sessionId===original.sessionId&&context.user_id===fresh.userId;
  }});
  return verifyAtomic(original.userId,body);
 };
}

// Requires a separately provisioned, trusted session-check pool. Never grant
// the application any direct access to provider-managed Auth tables.
// The pool's role and RLS must be independently reviewed before activation.
// Calls only the private boolean oracle. Never fall back to direct Auth reads.
export function createPostgresSessionChecker(sessionPool){
 if(!sessionPool||typeof sessionPool.query!=='function')throw Error('session_pool_required');
 return async function sessionActive(identity){
  if(!identity||typeof identity.userId!=='string'||typeof identity.sessionId!=='string'||
     !uuid.test(identity.userId)||!uuid.test(identity.sessionId)||
     !Number.isSafeInteger(identity.expiresAt)||identity.expiresAt<=Math.floor(Date.now()/1000))return false;
  const r=await sessionPool.query(
   'SELECT ae_session_private.session_active($1::uuid,$2::uuid) AS active',
   [identity.sessionId,identity.userId]);
  if(r?.command!=='SELECT'||r.rows?.length!==1||typeof r.rows[0].active!=='boolean')throw Error('invalid_session_check_response');
  return r.rows[0].active;
 };
}
// Administrative issuance boundary, never wire to arbitrary HTTP input.
// Both identity and assignment must be independently approved by the server.
// issuerPool is a dedicated INSERT-only registry role, not the verifier pool.
// Does not create a user, sign a challenge, or grant permission by itself.
export function createTrustedChallengeRegistrar({issuerPool,sessionActive}={}){
 if(!issuerPool||typeof issuerPool.query!=='function'||typeof sessionActive!=='function')throw Error('trusted_issuer_required');
 return async function register(identity,assignment){
  if(!identity||typeof identity.userId!=='string'||!uuid.test(identity.userId)||
    typeof identity.sessionId!=='string'||!uuid.test(identity.sessionId)||
    !Number.isSafeInteger(identity.expiresAt)||identity.expiresAt<=Math.floor(Date.now()/1000))throw Error('verified_identity_required');
  if(!assignment||typeof assignment!=='object'||Array.isArray(assignment)||
    Object.keys(assignment).length!==contextFields.length||
    !contextFields.every(k=>Object.hasOwn(assignment,k)&&typeof assignment[k]==='string')||
    assignment.user_id!==identity.userId)throw Error('approved_assignment_required');
  const c=Object.freeze({...assignment});
  const identitySnapshot=Object.freeze({userId:identity.userId,sessionId:identity.sessionId,expiresAt:identity.expiresAt});
  const resolver=createConfiguredChallengeResolver(JSON.stringify([c]));
  if(!(await resolver(c.user_id,c.nonce))||Date.parse(c.expires_at)>identitySnapshot.expiresAt*1000)throw Error('invalid_assignment_window');
  if(await sessionActive(identitySnapshot)!==true)throw Error('active_session_required');
  if(Date.now()>=Date.parse(c.expires_at)||Math.floor(Date.now()/1000)>=identitySnapshot.expiresAt)throw Error('invalid_assignment_window');
  const r=await issuerPool.query(
   `INSERT INTO ae_challenge_private.registered_challenges
    (user_id,contract_id,audience,task_id,nonce,public_key_b64url,issued_at,expires_at,session_id)
    VALUES ($1,$2,$3,$4,$5,$6,$7::timestamptz,$8::timestamptz,$9::uuid)`,[...contextFields.map(k=>c[k]),identitySnapshot.sessionId]);
  if(r?.command!=='INSERT'||r.rowCount!==1)throw Error('registry_insert_unconfirmed');
  return Object.freeze({registered:true,nonce:c.nonce,expires_at:c.expires_at});
 };
}

// Review-only issuance service. The only client-controlled selector is an
// opaque assignment ID. A trusted server resolver must authorize that specific
// assignment for the verified user/session; it must not echo client input or
// invent signer keys. Never expose raw registrar or role credentials.
// No provider writes occur until the current session and assignment are checked.
export function createSupabaseChallengeIssuer({auth,issuer,sessionActive,issuerPool,resolveAssignment}={}){
 if(typeof resolveAssignment!=='function')throw Error('trusted_assignment_resolver_required');
 const authenticate=createVerifiedSupabaseIdentityResolver({auth,issuer,sessionActive});
 const register=createTrustedChallengeRegistrar({issuerPool,sessionActive});
 const keys=['contract_id','audience','task_id','public_key_b64url'];
 return async function issue(accessToken,assignmentId){
  if(typeof assignmentId!=='string'||!(/^[A-Za-z0-9_-]{1,128}$/.test(assignmentId)))throw Error('invalid_assignment_id');
  const first=await authenticate(accessToken);
  const a=await resolveAssignment(first,assignmentId);
  if(!a||typeof a!=='object'||Array.isArray(a)||Object.keys(a).length!==keys.length||
    !keys.every(k=>Object.hasOwn(a,k)&&typeof a[k]==='string'))throw Error('approved_assignment_required');
  const approved=Object.freeze(Object.fromEntries(keys.map(k=>[k,a[k]])));
  const fresh=await authenticate(accessToken);
  if(fresh.userId!==first.userId||fresh.sessionId!==first.sessionId)throw Error('identity_changed');
  const now=Math.floor(Date.now()/1000);
  const again=await resolveAssignment(fresh,assignmentId);
  if(!again||Object.keys(again).length!==keys.length||!keys.every(k=>Object.hasOwn(again,k)&&again[k]===approved[k]))throw Error('assignment_changed');
  const expiry=Math.min(now+120,first.expiresAt,fresh.expiresAt);
  if(expiry-now<10)throw Error('insufficient_session_lifetime');
  const iso=s=>new Date(s*1000).toISOString().replace('.000Z','Z');
  const c={...approved,user_id:fresh.userId,nonce:crypto.randomUUID().replace(/-/g,''),issued_at:iso(now),expires_at:iso(expiry)};
  const receipt=await register(fresh,c);
  // No session ID, token, or server credentials are returned.
  return Object.freeze({...receipt,contract_id:c.contract_id,audience:c.audience,task_id:c.task_id,issued_at:c.issued_at});
 };
}

// Closed staging only. Load independently approved configuration from the
// trusted server, never request JSON. Config replacement requires draining
// the old instance; revoke existing challenges separately.
export function createConfiguredAssignmentResolver(configJson){
 if(typeof configJson!=='string'||configJson.length>65536)throw Error('invalid_assignment_config');
 let list;try{list=JSON.parse(configJson)}catch{throw Error('invalid_assignment_config')}
 if(!Array.isArray(list)||list.length>100)throw Error('invalid_assignment_config');
 const keys=['assignment_id','user_id','session_id','contract_id','audience','task_id','public_key_b64url','issued_at','expires_at'];
 const records=new Map();
 for(const a of list){
  if(!a||typeof a!=='object'||Array.isArray(a)||Object.keys(a).length!==keys.length||
   !keys.every(k=>Object.hasOwn(a,k)&&typeof a[k]==='string')||
   !/^[A-Za-z0-9_-]{1,128}$/.test(a.assignment_id)||!uuid.test(a.user_id)||!uuid.test(a.session_id)||
   !/^[A-Za-z0-9_-]{43}$/.test(a.public_key_b64url)||records.has(a.assignment_id))throw Error('invalid_assignment_config');
  normalizeEnvelope({schema:CHALLENGE_SCHEMA,contract_id:a.contract_id,proof_id:'0'.repeat(64),
   audience:a.audience,task_id:a.task_id,nonce:'0'.repeat(32),issued_at:a.issued_at,expires_at:a.expires_at});
  records.set(a.assignment_id,Object.freeze({...a}));
 }
 return async function resolveAssignment(identity,id){
  if(typeof id!=='string'||!identity||typeof identity.userId!=='string'||typeof identity.sessionId!=='string'||
    !Number.isSafeInteger(identity.expiresAt))return null;
  const a=records.get(id),now=Date.now();
  if(!a||a.user_id!==identity.userId||a.session_id!==identity.sessionId||
    identity.expiresAt*1000<=now||Date.parse(a.issued_at)>now||Date.parse(a.expires_at)<now+120000)return null;
  return {contract_id:a.contract_id,audience:a.audience,task_id:a.task_id,public_key_b64url:a.public_key_b64url};
 };
}
// Distinct pool objects do not prove distinct authenticated DB roles.
// Deployment operator must independently verify actual permissions.
// No endpoint, credentials or network setup is created by this factory.
export function createClosedStagingWorkService({auth,issuer,sessionPool,issuerPool,verifierPool,assignmentConfig}={}){
 if(!sessionPool||!issuerPool||!verifierPool||new Set([sessionPool,issuerPool,verifierPool]).size!==3)
  throw Error('separate_runtime_pools_required');
 const sessionActive=createPostgresSessionChecker(sessionPool);
 const resolveAssignment=createConfiguredAssignmentResolver(assignmentConfig);
 return Object.freeze({
  issue:createSupabaseChallengeIssuer({auth,issuer,sessionActive,issuerPool,resolveAssignment}),
  verify:createSupabaseAuthenticatedWorkVerifier({auth,pool:verifierPool,issuer,sessionActive})
 });
}

// Startup diagnostic for the closed-staging runtime. Never use admin
// credentials, SET ROLE impersonation, or caller-supplied role names.
// Connection factory/transport and secret injection are external obligations.
// This checks the sampled authenticated connection; it is not an ongoing
// permission lease, nor proof of TLS at a pooler's client-facing endpoint.
const runtimeGroups=Object.freeze({
 checker:Object.freeze(['ae_session_checker']),
 issuer:Object.freeze(['ae_challenge_issuer']),
 verifier:Object.freeze(['ae_challenge_reader','ae_reservation_caller'])
});
const runtimeCheckSql=`
WITH targets AS (
 SELECT
  (SELECT c.oid FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='ae_replay_private' AND c.relname='claims') AS ledger,
  (SELECT c.oid FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='ae_challenge_private' AND c.relname='registered_challenges') AS registry,
  (SELECT c.oid FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='auth' AND c.relname='sessions') AS sessions,
  (SELECT c.oid FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='auth' AND c.relname='users') AS users,
  (SELECT p.oid FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='ae_replay_private' AND p.proname='reserve' AND p.pronargs=2) AS legacy,
  (SELECT p.oid FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='ae_reservation_private' AND p.proname='reserve' AND p.pronargs=2) AS reservation,
  (SELECT p.oid FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='ae_session_private' AND p.proname='session_active' AND p.pronargs=2) AS oracle
)
SELECT
 (current_user=session_user AND session_user::text=$1 AND r.rolcanlogin
  AND NOT r.rolsuper AND NOT r.rolbypassrls AND NOT r.rolcreaterole
  AND NOT r.rolcreatedb AND NOT r.rolreplication) AS identity_ok,
 (ARRAY(SELECT x.rolname::text FROM pg_catalog.pg_roles x
  WHERE x.oid<>r.oid AND pg_catalog.pg_has_role(r.oid,x.oid,'MEMBER')
  ORDER BY x.rolname::text COLLATE "C")=$2::text[]
 AND NOT EXISTS(SELECT 1 FROM pg_catalog.pg_roles x WHERE x.rolname::text=ANY($2::text[])
  AND NOT pg_catalog.pg_has_role(r.oid,x.oid,'USAGE'))) AS groups_ok,
 (NOT pg_catalog.has_any_column_privilege(r.oid,t.ledger,'SELECT,INSERT,UPDATE,REFERENCES')
  AND NOT pg_catalog.has_table_privilege(r.oid,t.ledger,'DELETE,TRUNCATE,TRIGGER')
  AND NOT pg_catalog.has_function_privilege(r.oid,t.legacy,'EXECUTE')
  AND NOT pg_catalog.has_any_column_privilege(r.oid,t.sessions,'SELECT,INSERT,UPDATE,REFERENCES')
  AND NOT pg_catalog.has_table_privilege(r.oid,t.sessions,'DELETE,TRUNCATE,TRIGGER')
  AND NOT pg_catalog.has_any_column_privilege(r.oid,t.users,'SELECT,INSERT,UPDATE,REFERENCES')
  AND NOT pg_catalog.has_table_privilege(r.oid,t.users,'DELETE,TRUNCATE,TRIGGER')) AS sensitive_tables_denied,
 (pg_catalog.has_any_column_privilege(r.oid,t.registry,'SELECT')=($3='verifier')
  AND pg_catalog.has_any_column_privilege(r.oid,t.registry,'INSERT')=($3='issuer')
  AND NOT pg_catalog.has_any_column_privilege(r.oid,t.registry,'UPDATE,REFERENCES')
  AND NOT pg_catalog.has_table_privilege(r.oid,t.registry,'DELETE,TRUNCATE,TRIGGER')
  AND pg_catalog.has_function_privilege(r.oid,t.oracle,'EXECUTE')=($3='checker')
  AND pg_catalog.has_function_privilege(r.oid,t.reservation,'EXECUTE')=($3='verifier')) AS interface_ok
FROM targets t CROSS JOIN pg_catalog.pg_roles r
WHERE r.rolname=session_user
`;
export async function assertClosedStagingRuntimePools({sessionPool,issuerPool,verifierPool,expectedLogins}={}){
 const roles=['checker','issuer','verifier'];
 if(!expectedLogins||Object.keys(expectedLogins).length!==3||
    !roles.every(k=>Object.hasOwn(expectedLogins,k)&&typeof expectedLogins[k]==='string'&&/^[a-z][a-z0-9_]{0,62}$/.test(expectedLogins[k]))||
    new Set(roles.map(k=>expectedLogins[k])).size!==3)throw Error('invalid_runtime_login_config');
 const pools=[sessionPool,issuerPool,verifierPool];
 if(new Set(pools).size!==3||pools.some(p=>!p||typeof p.query!=='function'))throw Error('separate_runtime_pools_required');
 for(let i=0;i<roles.length;i++){
  const role=roles[i],result=await pools[i].query(runtimeCheckSql,[expectedLogins[role],runtimeGroups[role],role]);
  const row=result?.rows?.[0];
  if(result?.command!=='SELECT'||result.rows.length!==1||
    !row||!['identity_ok','groups_ok','sensitive_tables_denied','interface_ok'].every(k=>row[k]===true))
     throw Error('runtime_privilege_check_failed:'+role);
 }
 return true;
}
// Prefer this startup wrapper for any later hosted closed-staging activation.
export async function createCheckedClosedStagingWorkService(options){
 await assertClosedStagingRuntimePools(options);
 return createClosedStagingWorkService(options);
}
