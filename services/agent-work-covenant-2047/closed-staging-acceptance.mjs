// Review-only acceptance runner. Run only with explicitly authorized disposable
// identities and synthetic evidence in the isolated Rebuild, never production.
// The operator supplies verified transport, scoped service factory, independent
// administrator manifest observation and real Auth sign-out. No secrets are
// read, printed, stored or provisioned here. Results describe assertions only;
// this code cannot certify the provenance of injected dependencies.
const fail=code=>{throw Error(code)};
const requireOk=(condition,code)=>{if(!condition)fail(code)};
const manifest=async read=>{
 const x=await read();
 requireOk(x&&Number.isSafeInteger(x.claim_count)&&x.claim_count>=0&&typeof x.digest_hex==='string'&&/^[a-f0-9]{64}$/.test(x.digest_hex),'invalid_manifest_observation');
 return {claim_count:x.claim_count,digest_hex:x.digest_hex};
};
const same=(a,b)=>a.claim_count===b.claim_count&&a.digest_hex===b.digest_hex;
async function denied(action,code){
 try{await action()}catch(e){if(e?.message===code||e?.code===code)return;fail('unexpected_denial')}
 fail('unexpected_acceptance');
}
export async function runClosedStagingAcceptance({scope,openService,readManifest,primaryToken,otherToken,assignmentId,buildSignedBody,signOutPrimary}={}){
 requireOk(scope==='isolated-rebuild-synthetic-only','isolated_scope_required');
 requireOk([openService,readManifest,buildSignedBody,signOutPrimary].every(x=>typeof x==='function'),'acceptance_dependencies_required');
 requireOk(typeof primaryToken==='string'&&typeof otherToken==='string'&&primaryToken!==otherToken&&typeof assignmentId==='string','distinct_fixture_sessions_required');
 let runtime;
 const reopen=async()=>{
  if(runtime){await runtime.close();runtime=undefined}
  runtime=await openService();
  requireOk(runtime&&typeof runtime.close==='function'&&typeof runtime.service?.issue==='function'&&typeof runtime.service?.verify==='function','invalid_service_factory');
  return runtime.service;
 };
 try{
  const before=await manifest(readManifest);
  let service=await reopen();
  await denied(()=>service.issue(otherToken,assignmentId),'approved_assignment_required');
  const issued=await service.issue(primaryToken,assignmentId);
  requireOk(issued?.registered===true,'issuance_not_confirmed');
  const body=await buildSignedBody(issued);
  await denied(()=>service.verify(otherToken,body),'replay_store_unavailable');
  requireOk(same(before,await manifest(readManifest)),'unexpected_preverification_ledger_change');
  service=await reopen();
  const race=await Promise.allSettled([service.verify(primaryToken,body),service.verify(primaryToken,body)]);
  const successes=race.filter(x=>x.status==='fulfilled'),failures=race.filter(x=>x.status==='rejected');
  requireOk(successes.length===1&&failures.length===1,'concurrent_single_use_not_confirmed');
  const receipt=successes[0].value;
  requireOk(receipt?.status==='single_use_proof_reference_accepted'&&receipt.payment_verified===false,'unexpected_receipt');
  requireOk(failures[0].reason?.message==='replay_detected_or_store_unavailable'||failures[0].reason?.code==='replay_detected_or_store_unavailable','unexpected_race_denial');
  const after=await manifest(readManifest);
  requireOk(after.claim_count===before.claim_count+1&&after.digest_hex!==before.digest_hex,'single_claim_not_confirmed');
  service=await reopen();
  await denied(()=>service.verify(primaryToken,body),'replay_detected_or_store_unavailable');
  requireOk(await signOutPrimary()===true,'signout_unconfirmed');
  service=await reopen();
  await denied(()=>service.issue(primaryToken,assignmentId),'active_session_required');
  await denied(()=>service.verify(primaryToken,body),'active_session_required');
  requireOk(same(after,await manifest(readManifest)),'unexpected_postverification_ledger_change');
  // No identity, token, challenge, evidence, receipt, or digest returned.
  return Object.freeze({assertions_passed:true,claim_delta:1,concurrent_single_use:true,reconnect_replay_denied:true,logout_denied:true,dependency_provenance:'operator_must_verify'});
 }finally{if(runtime&&typeof runtime.close==='function')await runtime.close()}
}
