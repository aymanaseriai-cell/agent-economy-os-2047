// Isolated synthetic Rebuild only. No automatic endpoint registration, network
// setup, credentials, or production activation. Mount only after provider-specific
// transport and independently verified restricted runtime acceptance.
import {parseJsonNoDuplicateKeys} from './core.mjs';
import {createCheckedClosedStagingWorkService} from './server-bound-work-verifier.mjs';

const SCOPE='isolated-rebuild-synthetic-only';
const LIMIT=16384;
const verifyKeys=['contract','contract_id','submission','envelope','signature_b64url'];
const issueKeys=['registered','nonce','expires_at','contract_id','audience','task_id','issued_at'];
const negative=['signer_identity_verified','buyer_acceptance_verified','execution_independently_verified','payment_verified','onchain_settlement_verified'];
const exactKeys=(value,keys)=>value!==null&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).length===keys.length&&keys.every(k=>Object.hasOwn(value,k));
const reply=(status,body)=>new Response(JSON.stringify(body),{status,headers:{
 'content-type':'application/json; charset=utf-8','cache-control':'no-store',
 'x-content-type-options':'nosniff','content-security-policy':"default-src 'none'; frame-ancestors 'none'",
 'referrer-policy':'no-referrer'
}});
const reject=(status,code)=>reply(status,{ok:false,error:{code}});
class RequestError extends Error{constructor(status,code){super(code);this.status=status}}
async function readBody(request,bodyReadTimeoutMs){
 const type=request.headers.get('content-type')||'';
 if(!/^application\/json(?:\s*;\s*charset\s*=\s*utf-8)?$/i.test(type))throw new RequestError(415,'expected_json');
 if(request.headers.has('content-encoding'))throw new RequestError(415,'unsupported_content_encoding');
 const claimed=request.headers.get('content-length');
 if(claimed!==null&&(!/^(0|[1-9][0-9]*)$/.test(claimed)||!Number.isSafeInteger(Number(claimed))))throw new RequestError(400,'invalid_content_length');
 if(claimed!==null&&Number(claimed)>LIMIT)throw new RequestError(413,'request_too_large');
 if(!request.body)throw new RequestError(400,'missing_body');
 const reader=request.body.getReader(),chunks=[];let size=0,complete=false,timer,abort;
 const stopped=new Promise((_,reject)=>{
  abort=()=>reject(new RequestError(400,'request_aborted'));
  request.signal.addEventListener('abort',abort,{once:true});
  if(request.signal.aborted)abort();
  timer=setTimeout(()=>reject(new RequestError(408,'request_body_timeout')),bodyReadTimeoutMs);
 });
 const collect=async()=>{
  for(;;){
   let chunk;
   try{chunk=await reader.read()}
   catch(error){
    // Deno can fail the HTTP body read before notifying the request signal.
    const TransportError=globalThis.Deno?.errors?.Http;
    if(request.signal.aborted||(typeof TransportError==='function'&&error instanceof TransportError))
     throw new RequestError(400,'request_aborted');
    throw error;
   }
   const {done,value}=chunk;
   if(done){complete=true;break}
   size+=value.byteLength;
   if(size>LIMIT)throw new RequestError(413,'request_too_large');
   if(value.byteLength)chunks.push(value);
  }
 };
 try{await Promise.race([collect(),stopped])}
 finally{
  clearTimeout(timer);
  request.signal.removeEventListener('abort',abort);
  if(!complete)void reader.cancel().catch(()=>{});
  reader.releaseLock();
 }
 if(claimed!==null&&Number(claimed)!==size)throw new RequestError(400,'invalid_content_length');
 const bytes=new Uint8Array(size);let offset=0;
 for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.byteLength}
 try{return parseJsonNoDuplicateKeys(new TextDecoder('utf-8',{fatal:true}).decode(bytes))}
 catch{throw new RequestError(400,'invalid_json')}
}
const authDenials=new Set(['invalid_access_token','invalid_verified_claims','server_grant_required','active_session_required','identity_changed','approved_assignment_required','assignment_changed','registered_challenge_required','session_binding_required','registered_challenge_changed','session_context_not_authorized']);
const inputDenials=new Set(['invalid_work_request','invalid_assignment_id','invalid_assignment_window','insufficient_session_lifetime','challenge_context_mismatch','challenge_not_current','challenge_contract_mismatch','local_evidence_checks_failed','self_report_not_independent_evidence','challenge_proof_mismatch','invalid_challenge_signature']);
function issueReceipt(result){
 if(!result||result.registered!==true||!issueKeys.slice(1).every(k=>typeof result[k]==='string'))throw Error('invalid_service_receipt');
 return Object.fromEntries(issueKeys.map(k=>[k,result[k]]));
}
function verificationReceipt(result){
 if(!result||result.status!=='single_use_proof_reference_accepted'||result.signature_valid!==true||result.technical_checks_passed!==true||
 !['proof_id','contract_id'].every(k=>typeof result[k]==='string'&&/^[a-f0-9]{64}$/.test(result[k]))||
 !negative.every(k=>result[k]===false))throw Error('invalid_service_receipt');
 return {status:result.status,proof_id:result.proof_id,contract_id:result.contract_id,signature_valid:true,technical_checks_passed:true,...Object.fromEntries(negative.map(k=>[k,false]))};
}
// Pure request adapter, independently testable with synthetic service doubles.
// A scope string alone is not a deployment authorization.
export function createSyntheticClosedStagingHandler({scope,service,mountPath='/v1/closed-staging',bodyReadTimeoutMs=5000}={}){
 if(scope!==SCOPE)throw Error('isolated_scope_required');
 if(typeof service?.issue!=='function'||typeof service?.verify!=='function')throw Error('checked_service_required');
 if(typeof mountPath!=='string'||!/^\/(?:[a-z0-9_-]+\/)*[a-z0-9_-]+$/.test(mountPath)||mountPath.length>200)throw Error('invalid_mount_path');
 if(!Number.isInteger(bodyReadTimeoutMs)||bodyReadTimeoutMs<1||bodyReadTimeoutMs>30000)throw Error('invalid_body_read_timeout');
 const issue=mountPath+'/issue',verify=mountPath+'/verify';
 return async function handler(request){
  try{
   const url=new URL(request.url);
   if(url.search||url.hash||![issue,verify].includes(url.pathname))return reject(404,'not_found');
   if(request.method!=='POST')return reject(405,'method_not_allowed');
   const header=request.headers.get('authorization')||'';
   if(header.length>16391||!/^Bearer [A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/i.test(header))return reject(401,'access_token_required');
   const token=header.slice(7);
   const body=await readBody(request,bodyReadTimeoutMs);
   if(request.signal.aborted)return reject(400,'request_aborted');
   if(url.pathname===issue){
    if(!exactKeys(body,['assignment_id'])||typeof body.assignment_id!=='string'||!/^[A-Za-z0-9_-]{1,128}$/.test(body.assignment_id))return reject(400,'invalid_request');
    return reply(200,{ok:true,result:issueReceipt(await service.issue(token,body.assignment_id))});
   }
   if(!exactKeys(body,verifyKeys))return reject(400,'invalid_request');
   return reply(200,{ok:true,result:verificationReceipt(await service.verify(token,body))});
  }catch(e){
   if(e instanceof RequestError)return reject(e.status,e.message);
   const code=e?.code||e?.message;
   if(authDenials.has(code))return reject(403,'access_denied');
   if(inputDenials.has(code))return reject(400,'invalid_request');
   if(code==='replay_detected_or_store_unavailable'||code==='replay_store_unavailable')return reject(409,'verification_not_accepted');
   return reject(503,'service_unavailable');
  }
 };
}
// The only hosted composition path: check the actual restricted DB identities
// first. Injected transport and configuration remain operator responsibilities.
export async function createCheckedClosedStagingHttpHandler({scope,mountPath,bodyReadTimeoutMs,...options}={}){
 if(scope!==SCOPE)throw Error('isolated_scope_required');
 const service=await createCheckedClosedStagingWorkService(options);
 return createSyntheticClosedStagingHandler({scope,mountPath,bodyReadTimeoutMs,service});
}
