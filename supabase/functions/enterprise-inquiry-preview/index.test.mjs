// Offline handler tests. Node 22+: node --experimental-strip-types --test index.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';

const endpoint = 'https://example.invalid';
const fakeKey = 'sb_secret_' + 'local-test-only';
const fakeCaller = 'a'.repeat(64); // synthetic only
const fakeLegacy = 'legacy-test-only';
const fakePublic = 'sb_publishable_' + 'local-test-only';
const valid = {organization:' Example team ',contact_email:' QA@example.invalid ',buyer_type:'other',agent_volume_band:'exploring',use_case:'Synthetic request for offline handler testing.',consent_for_reply:true};

test('enterprise inquiry handler (no network)', async (t) => {
  let handler, calls = [], response;
  const originalFetch = globalThis.fetch;
  const originalDeno = globalThis.Deno;
  globalThis.Deno = {env:{get:(name)=>({SUPABASE_URL:endpoint,ENTERPRISE_INQUIRY_CALLER_TOKEN:fakeCaller,SUPABASE_SECRET_KEYS:JSON.stringify({default:fakeKey,other:'sb_secret_other-test-only'}),SUPABASE_SERVICE_ROLE_KEY:fakeLegacy,SUPABASE_PUBLISHABLE_KEYS:JSON.stringify({default:fakePublic})})[name]},serve:(fn)=>{handler=fn;}};
  globalThis.fetch = async (url, options) => {calls.push({url,options});return response();};
  try {
    await import('./index.ts');
    const send = (body, key=fakeCaller, method='POST') => handler(new Request(endpoint,{method,headers:{'x-enterprise-intake-token':key},...(method==='POST'?{body:typeof body==='string'?body:JSON.stringify(body)}:{})}));
    const expect = async (res, status, body) => {assert.equal(res.status,status);assert.deepEqual(await res.json(),body);};
    await t.test('reject unauthorized request',async()=>{await expect(await send(valid,'wrong'),403,{error:'forbidden'});});
    await t.test('deny all provider API keys as caller credentials',async()=>{
      for(const headers of [{apikey:fakeKey},{'x-enterprise-intake-token':fakeKey},{'x-enterprise-intake-token':fakePublic},{'x-enterprise-intake-token':fakeLegacy},{apikey:fakeLegacy},{Authorization:'Bearer '+fakeLegacy},{apikey:fakeLegacy,Authorization:'Bearer '+fakeLegacy},{apikey:fakePublic},{apikey:'sb_secret_other-test-only'},{Authorization:'Bearer '+fakeKey}]){
        await expect(await handler(new Request(endpoint,{method:'GET',headers})),403,{error:'forbidden'});
      }
      assert.equal(calls.length,0);
    });
    await t.test('deny storage access without a valid default modern key',async()=>{
      const prev=globalThis.Deno.env.get;
      try{
        for(const config of ['{}','not-json',JSON.stringify({default:fakePublic})]){
          globalThis.Deno.env.get=name=>name==='SUPABASE_SECRET_KEYS'?config:prev(name);
          await expect(await send(valid),503,{error:'unavailable'});
        }
      } finally {globalThis.Deno.env.get=prev;}
      assert.equal(calls.length,0);
    });
    await t.test('fail closed without a dedicated valid caller token',async()=>{
      const prev=globalThis.Deno.env.get;
      try{
        for(const token of [undefined,'',fakeKey,'a'.repeat(63),'G'.repeat(64)]){
          globalThis.Deno.env.get=name=>name==='ENTERPRISE_INQUIRY_CALLER_TOKEN'?token:prev(name);
          await expect(await send(valid),403,{error:'forbidden'});
        }
      } finally {globalThis.Deno.env.get=prev;}
      assert.equal(calls.length,0);
    });
    await t.test('reject unsupported method',async()=>{await expect(await send(valid,fakeCaller,'GET'),405,{error:'method_not_allowed'});});
    await t.test('reject malformed JSON',async()=>{await expect(await send('{'),400,{error:'invalid_request'});});
    await t.test('reject oversized body',async()=>{await expect(await send('x'.repeat(8193)),413,{error:'too_large'});});
    await t.test('enforce limit in UTF-8 bytes',async()=>{await expect(await send('é'.repeat(4097)),413,{error:'too_large'});});
    await t.test('cancel oversized streamed request',async()=>{
      let cancelled=false;
      const stream=new ReadableStream({start(c){c.enqueue(new Uint8Array(8192));c.enqueue(new Uint8Array(1));},cancel(){cancelled=true;}});
      const req=new Request(endpoint,{method:'POST',headers:{'x-enterprise-intake-token':fakeCaller},body:stream,duplex:'half'});
      await expect(await handler(req),413,{error:'too_large'});
      assert.equal(cancelled,true);
    });
    await t.test('stalled request is bounded and never reaches storage', {timeout:10000}, async()=>{
      let cancelled=0;
      const stream=new ReadableStream({start(c){c.enqueue(new Uint8Array([123]));},cancel(){cancelled++;return new Promise(()=>{});}});
      const req=new Request(endpoint,{method:'POST',headers:{'x-enterprise-intake-token':fakeCaller},body:stream,duplex:'half'});
      await expect(await handler(req),408,{error:'body_timeout'});
      assert.equal(calls.length,0);assert.equal(cancelled,1);assert.equal(stream.locked,false);
    });
    await t.test('aborted request never reaches storage', {timeout:2000}, async()=>{
      let cancelled=0;
      const ctrl=new AbortController();
      const stream=new ReadableStream({cancel(){cancelled++;}});
      const req=new Request(endpoint,{method:'POST',headers:{'x-enterprise-intake-token':fakeCaller},body:stream,duplex:'half',signal:ctrl.signal});
      const pending=handler(req);ctrl.abort();
      await expect(await pending,408,{error:'body_aborted'});
      assert.equal(calls.length,0);assert.equal(cancelled,1);assert.equal(stream.locked,false);
    });
    await t.test('reject invalid UTF-8 before JSON parsing',async()=>{
      const req=new Request(endpoint,{method:'POST',headers:{'x-enterprise-intake-token':fakeCaller},body:new Uint8Array([34,255,34])});
      await expect(await handler(req),400,{error:'invalid_request'});
    });
    await t.test('allow exact byte limit to reach JSON validation',async()=>{await expect(await send(' '.repeat(8188)+'null'),422,{error:'invalid_input'});});
    await t.test('require consent and reject honeypot',async()=>{await expect(await send({...valid,consent_for_reply:false}),422,{error:'invalid_input'});await expect(await send({...valid,website:'spam'}),422,{error:'invalid_input'});assert.equal(calls.length,0);});
    await t.test('accept and normalize valid payload',async()=>{response=()=>new Response(null,{status:201});await expect(await send(valid),202,{status:'accepted_if_new'});assert.equal(calls.length,1);assert.equal(calls[0].url,endpoint+'/rest/v1/enterprise_inquiries');assert.equal(calls[0].options.headers.apikey,fakeKey);assert.equal(JSON.stringify(calls[0]).includes(fakeCaller),false);assert.equal(JSON.parse(calls[0].options.body).contact_email,'qa@example.invalid');assert.equal(JSON.parse(calls[0].options.body).organization,'Example team');});
    await t.test('handle duplicate',async()=>{response=()=>Response.json({code:'23505'},{status:409});await expect(await send(valid),202,{status:'accepted_if_new'});});
    await t.test('handle rate limit',async()=>{response=()=>Response.json({code:'P0001',message:'inquiry rate exceeded'},{status:400});await expect(await send(valid),429,{error:'rate_limited'});});
    await t.test('hide upstream errors',async()=>{response=()=>Response.json({message:'private database detail'},{status:500});await expect(await send(valid),503,{error:'storage_unavailable'});});
    await t.test('storage timeout aborts once without retry', {timeout:10000}, async()=>{
      const before=calls.length;
      response=()=>new Promise(()=>{});
      await expect(await send(valid),503,{error:'storage_unavailable'});
      assert.equal(calls.length,before+1);
      assert.equal(calls.at(-1).options.signal.aborted,true);
      assert.equal(calls.at(-1).options.redirect,'error');
    });
    await t.test('storage error response read is also bounded', {timeout:10000}, async()=>{
      const before=calls.length;
      response=()=>new Response(new ReadableStream({}),{status:503});
      await expect(await send(valid),503,{error:'storage_unavailable'});
      assert.equal(calls.length,before+1);
      assert.equal(calls.at(-1).options.signal.aborted,true);
    });
    await t.test('handle storage connection failure',async()=>{response=()=>{throw new Error('offline')};await expect(await send(valid),503,{error:'storage_unavailable'});});
  } finally {globalThis.fetch=originalFetch;if(originalDeno===undefined)delete globalThis.Deno;else globalThis.Deno=originalDeno;}
});
