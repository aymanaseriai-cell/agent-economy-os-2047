// Deno 2.5.6: deno test --allow-net=127.0.0.1 tests/work_covenant/test_closed_staging_deno_transport.mjs
// Loopback only; synthetic service, no secrets, database, or hosted requests.
import {createSyntheticClosedStagingHandler} from '../../services/agent-work-covenant-2047/closed-staging-http.mjs';

const check=(condition,message)=>{if(!condition)throw new Error(message)};
const path='/v1/closed-staging/issue';
const token='Bearer synthetic.local.fixture';
const host='127.0.0.1';
const encoder=new TextEncoder();

Deno.test('local HTTP: interrupted body does not reach service; deadline and next request stay intact',async()=>{
 let calls=0;
 const observations=new Map();
 const disconnectStarted=Promise.withResolvers();
 const disconnectFinished=Promise.withResolvers();
 const deny=()=>{calls++;throw new Error('session_context_not_authorized')};
 const handler=createSyntheticClosedStagingHandler({
  scope:'isolated-rebuild-synthetic-only',service:{issue:deny,verify:deny}
 });
 const server=Deno.serve({hostname:host,port:0,onListen(){}},async req=>{
  const name=req.headers.get('x-local-case');
  if(name==='disconnect')disconnectStarted.resolve();
  const result=await handler(req);
  observations.set(name,{status:result.status,calls});
  if(name==='disconnect')disconnectFinished.resolve();
  return result;
 });
 const address='http://'+host+':'+server.addr.port+path;
 const normal=async(name,status,authorized)=>{
  const headers={'content-type':'application/json','x-local-case':name};
  if(authorized)headers.authorization=token;
  const res=await fetch(address,{headers,method:'POST',body:'{"assignment_id":"demo"}',signal:AbortSignal.timeout(3000)});
  await res.text();
  check(res.status===status,name+': status '+res.status);
 };
 const partial=async name=>{
  const conn=await Deno.connect({hostname:host,port:server.addr.port});
  const frame=['POST '+path+' HTTP/1.1','Host: '+host,'Content-Type: application/json','Content-Length: 24',
   'Authorization: '+token,'X-Local-Case: '+name,'Connection: close','','{"assignment_id":'].join('\r\n');
  const bytes=encoder.encode(frame);
  for(let offset=0;offset<bytes.length;)offset+=await conn.write(bytes.subarray(offset));
  return conn;
 };
 const wait=async(promise,message)=>{
  let timer;
  try{return await Promise.race([promise,new Promise((_,reject)=>{timer=setTimeout(()=>reject(new Error(message)),2200)})])}
  finally{clearTimeout(timer)}
 };
 try{
  await normal('unauthorized',401,false);
  await normal('initial',403,true);
  const disconnected=await partial('disconnect');
  try{await wait(disconnectStarted.promise,'server did not start request')}
  finally{disconnected.close()}
  await wait(disconnectFinished.promise,'server did not finish disconnected request');
  const result=observations.get('disconnect');
  check(result.status===400&&result.calls===1,'disconnect classified '+result.status+'; service calls '+result.calls);
  const stalled=await partial('stalled');
  const bytes=new Uint8Array(1024);
  let stallTimer;
  try{
   const n=await Promise.race([stalled.read(bytes),new Promise((_,reject)=>{stallTimer=setTimeout(()=>reject(new Error('body deadline did not fire')),8000)})]);
   check(n>0&&new TextDecoder().decode(bytes.subarray(0,n)).startsWith('HTTP/1.1 408 '),'stalled body did not return 408');
   check(observations.get('stalled').calls===1,'stalled body reached service');
  }finally{clearTimeout(stallTimer);stalled.close()}
  await normal('next',403,true);
  check(calls===2,'unexpected service call count');
 }finally{await server.shutdown()}
});
