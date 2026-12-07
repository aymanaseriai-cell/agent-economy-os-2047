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
    expected_audience:c.audience,expected_task_id:c.task_id,expected_nonce:c.nonce,reserveReplayKey});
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
