import test from "node:test";
import assert from "node:assert/strict";
import {workerFetch} from "./worker.mjs";

const base="https://failover.example";
const compileInput={task:{title:"Deliver JSON report"},criteria:[{id:"report_exists",type:"artifact_exists",artifact:"report.json"}]};
const post=(path,payload)=>new Request(base+path,{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(payload)});

test("primary GET succeeds and preserves status",async()=>{
  let count=0;
  const r=await workerFetch(new Request(base+"/health"),{},async req=>{count++;assert.ok(req.url.startsWith("https://jzallxzbbdtelcpabfgr.supabase.co/"));return new Response(JSON.stringify({ok:true}),{status:200,headers:{"content-type":"application/json"}});});
  assert.equal(count,1);assert.equal(r.status,200);
  assert.equal(r.headers.get("x-agent-economy-upstream"),"supabase-primary");
});
test("health/read fallback after 503",async()=>{
  const r=await workerFetch(new Request(base+"/health"),{},async()=>new Response("fail",{status:503}));
  assert.equal(r.status,200);
  assert.equal(r.headers.get("x-agent-economy-upstream"),"cloudflare-local-v4");
  assert.equal((await r.json()).service,"agent-work-covenant-2047");
});
test("network errors fallback to local computation for POST",async()=>{
  const r=await workerFetch(post("/v1/compile",compileInput),{},async()=>{throw Error("unreachable")});
  assert.equal(r.status,200);
  const obj=await r.json();
  assert.equal(obj.status,"compiled");
  assert.match(obj.contract_id,/^[0-9a-f]{64}$/);
});
test("evaluate can run when primary unavailable",async()=>{
  const fail=async()=>{throw Error("network");};
  const compile=await (await workerFetch(post("/v1/compile",compileInput),{},fail)).json();
  const r=await workerFetch(post("/v1/evaluate",{contract:compile.contract,contract_id:compile.contract_id,submission:{artifacts:[{name:"report.json",content:"ok"}]}}),{},fail);
  const obj=await r.json();
  assert.equal(obj.status,"local_checks_passed");
  assert.equal(obj.payment_verified,false);
});
test("429 and 500 do not fail over",async()=>{
  for(const code of [401,403,429,500]) {
    let calls=0;
    const r=await workerFetch(new Request(base+"/health"),{},async()=>{calls++;return new Response("blocked",{status:code})});
    assert.equal(r.status,code);
    assert.equal(calls,1);
  }
});
test("unknown stateful endpoint is never proxied",async()=>{
  let calls=0;
  const r=await workerFetch(post("/x402/settle",{amount:1}),{},async()=>{calls++;return new Response("bad")});
  assert.equal(r.status,404); assert.equal(calls,0);
});
test("POST to GET-only route fails closed",async()=>{
  let calls=0;
  const r=await workerFetch(post("/health",{}),{},async()=>{calls++;return new Response("bad")});
  assert.equal(r.status,405);assert.equal(calls,0);
});
test("over-large POST is rejected before upstream",async()=>{
  let calls=0;
  const r=await workerFetch(new Request(base+"/v1/compile",{method:"POST",headers:{"content-type":"application/json"},body:"x".repeat(17000)}),{},async()=>{calls++;return new Response("bad")});
  assert.equal(r.status,413);assert.equal(calls,0);
});
test("credentials are not forwarded to public stateless upstream",async()=>{
  const r=await workerFetch(new Request(base+"/health",{headers:{authorization:"Bearer hidden",cookie:"session=hidden"}}),{},async req=>{
    assert.equal(req.headers.has("authorization"),false);
    assert.equal(req.headers.has("cookie"),false);
    return new Response("ok");
  });
  assert.equal(r.status,200);
});
test("HEAD request returns no body",async()=>{
  const r=await workerFetch(new Request(base+"/health",{method:"HEAD"}),{},async()=>new Response("not empty"));
  assert.equal(r.status,200);
  assert.equal(await r.text(),"");
});
test("OPTIONS handled locally without external calls",async()=>{
  let count=0;
  const r=await workerFetch(new Request(base+"/v1/compile",{method:"OPTIONS"}),{},async()=>{count++;throw Error()});
  assert.equal(r.status,204);assert.equal(count,0);
});

test("Cloudflare 530 origin/DNS failure uses local fallback",async()=>{
 const r=await workerFetch(new Request(base+"/health"),{},async()=>new Response("origin error",{status:530}));
 assert.equal(r.status,200);
 assert.equal(r.headers.get("x-agent-economy-upstream"),"cloudflare-local-v4");
});

test("discovery stays on the public gateway without an upstream request",async()=>{
  let called=0;
  for(const path of ["/","/.well-known/agent.json"]) {
    const r=await workerFetch(new Request(base+path,{headers:{host:"attacker.invalid"}}),{},async()=>{
      called++;throw Error("should not fetch upstream");});
    assert.equal(r.status,200);
    assert.equal(r.headers.get("x-agent-economy-upstream"),"cloudflare-discovery-v4");
    const data=await r.json();
    assert.equal(data.service_url,"https://agent-economy-wc-failover.agent-economy-os2047.workers.dev");
    assert.equal(data.payment_required,false);
  }
  assert.equal(called,0);
});
test("OpenAPI server is pinned to the Cloudflare gateway even if primary fails",async()=>{
  let calls=0;
  const r=await workerFetch(new Request(base+"/openapi.json"),{},async()=>{
    calls++;return new Response("origin down",{status:530});});
  assert.equal(r.status,200);
  assert.equal((await r.json()).servers[0].url,
    "https://agent-economy-wc-failover.agent-economy-os2047.workers.dev");
  assert.equal(calls,0);
});
test("HEAD discovery is bodyless, POST discovery cannot be used for writes",async()=>{
  const h=await workerFetch(new Request(base+"/openapi.json",{method:"HEAD"}),{},async()=>{throw Error("unexpected");});
  assert.equal(h.status,200);
  assert.equal(await h.text(),"");
  const p=await workerFetch(post("/openapi.json",{}),{},async()=>{throw Error("unexpected");});
  assert.equal(p.status,405);
});


test("public stateless gateway never forwards upstream session cookies or credentialed CORS", async()=>{
  const r=await workerFetch(new Request(base+"/health"),{},async()=>new Response("ok",{headers:{"set-cookie":"synthetic=1; Path=/","set-cookie2":"synthetic=2","access-control-allow-credentials":"true","access-control-allow-origin":"https://other.invalid"}}));
  assert.equal(r.status,200);
  for(const h of ["set-cookie","set-cookie2","access-control-allow-credentials"]) assert.equal(r.headers.has(h),false);
  assert.equal(r.headers.get("access-control-allow-origin"),"*");
  assert.equal(r.headers.get("cache-control"),"no-store");
});
test("public preflight explicitly advertises HEAD",async()=>{
  const r=await workerFetch(new Request(base+"/health",{method:"OPTIONS"}),{},async()=>{throw Error("unexpected upstream")});
  assert.equal(r.status,204);
  assert.ok(r.headers.get("access-control-allow-methods").split(",").map(x=>x.trim()).includes("HEAD"));
});

const root = "https://worker.invalid";
const failFetch = async () => { throw new Error("stub upstream unavailable"); };

test("Worker liveness is distinct from primary or fallback, without fetching either", async () => {
  let calls = 0;
  const r = await workerFetch(new Request(root + "/worker-health"), {}, async () => {
    calls++;
    return failFetch();
  });
  assert.equal(r.status, 200);
  assert.equal(calls, 0);
  assert.deepEqual(await r.json(), { ok: true, scope: "worker-only", upstream_checked: false });
  assert.equal(r.headers.get("x-agent-economy-upstream"), null);
  assert.equal(r.headers.get("cache-control"), "no-store");
  assert.equal(r.headers.get("set-cookie"), null);
});

test("HEAD liveness has no body and performs no upstream operation", async () => {
  let calls = 0;
  const r = await workerFetch(new Request(root + "/worker-health", { method: "HEAD" }), {}, async () => {
    calls++;
    return failFetch();
  });
  assert.equal(r.status, 200);
  assert.equal(await r.text(), "");
  assert.equal(calls, 0);
});

test("liveness is an exact route that rejects writes without forwarding", async () => {
  let calls = 0;
  const fake = async () => { calls++; return failFetch(); };
  const r = await workerFetch(new Request(root + "/worker-health", { method: "POST" }), {}, fake);
  assert.equal(r.status, 405);
  assert.equal(r.headers.get("allow"), "GET, HEAD");
  assert.equal((await workerFetch(new Request(root + "/worker-health/extra"), {}, fake)).status, 404);
  assert.equal(calls, 0);
});

test("existing service health remains separate and reports fallback attribution", async () => {
  let calls = 0;
  const r = await workerFetch(new Request(root + "/health"), {}, async () => {
    calls++;
    return new Response("synthetic unavailable", { status: 503 });
  });
  assert.equal(calls, 1);
  assert.equal(r.status, 200);
  assert.equal(r.headers.get("x-agent-economy-upstream"), "cloudflare-local-v4");
});


test("query strings on the allowlisted routes fail closed before any provider call",async()=>{
 let calls=0;const upstream=async()=>{calls++;return new Response("unexpected")};
 for(const path of ["/health?x=1","/demo?x=1","/worker-health?x=1","/v1/compile?x=1"]){
   const req=path.startsWith("/v1/")?post(path,compileInput):new Request(base+path);
   assert.equal((await workerFetch(req,{},upstream)).status,400);
 }
 assert.equal(calls,0);
});
test("ambiguous or malformed JSON and incorrect content type denied before upstream",async()=>{
 let calls=0;const upstream=async()=>{calls++;return new Response("unexpected")};
 for(const body of ['{"task":{},"task":{}}','{"task":{"title":"one","ti\\u0074le":"two"}}','[]','null','{','']){
   const req=new Request(base+"/v1/compile",{method:"POST",headers:{"content-type":"application/json"},body});
   assert.equal((await workerFetch(req,{},upstream)).status,400);
 }
 const wrong=new Request(base+"/v1/compile",{method:"POST",headers:{"content-type":"text/plain"},body:"{}"});
 assert.equal((await workerFetch(wrong,{},upstream)).status,400);
 const utf=new Request(base+"/v1/compile",{method:"POST",headers:{"content-type":"application/json"},body:new Uint8Array([0xc3,0x28])});
 assert.equal((await workerFetch(utf,{},upstream)).status,400);
 assert.equal(calls,0);
});
test("upstream redirect is not relayed or retried",async()=>{
 for(const status of [301,302,307,308]){
   let calls=0;
   const r=await workerFetch(post("/v1/compile",compileInput),{},async()=>{calls++;return new Response(null,{status,headers:{location:"https://untrusted.invalid/"}})});
   assert.equal(r.status,502);assert.equal(r.headers.has("location"),false);assert.equal(calls,1);
 }
});
test("all upstream 4xx statuses are preserved without fallback",async()=>{
 for(const status of [400,401,403,404,405,408,409,413,415,422,429,451]){
   let calls=0;
   const r=await workerFetch(post("/v1/compile",compileInput),{},async()=>{calls++;return new Response("denied",{status})});
   assert.equal(r.status,status);assert.equal(r.headers.get("x-agent-economy-upstream"),"supabase-primary");assert.equal(calls,1);
 }
});


test("stalled body times out without waiting for cancellation or contacting upstream", {timeout:10000}, async()=>{
  let calls=0, cancelled=0;
  const stream=new ReadableStream({
    start(c){c.enqueue(new TextEncoder().encode("{"));},
    cancel(){cancelled++;return new Promise(()=>{});}
  });
  const req=new Request(base+"/v1/compile",{method:"POST",headers:{"content-type":"application/json"},body:stream,duplex:"half"});
  const r=await workerFetch(req,{},async()=>{calls++;return new Response("unexpected");});
  assert.equal(r.status,408);
  assert.equal((await r.json()).error.code,"request_body_timeout");
  assert.equal(calls,0);assert.equal(cancelled,1);assert.equal(stream.locked,false);
});

test("aborted body fails closed before provider access", {timeout:2000}, async()=>{
  let calls=0, cancelled=0;
  const ctrl=new AbortController();
  const stream=new ReadableStream({cancel(){cancelled++;}});
  const req=new Request(base+"/v1/compile",{method:"POST",headers:{"content-type":"application/json"},body:stream,duplex:"half",signal:ctrl.signal});
  const pending=workerFetch(req,{},async()=>{calls++;return new Response("unexpected");});
  ctrl.abort();
  const r=await pending;
  assert.equal(r.status,408);
  assert.equal((await r.json()).error.code,"request_body_aborted");
  assert.equal(calls,0);assert.equal(cancelled,1);assert.equal(stream.locked,false);
});

test("oversized streaming body is denied even if cancel never resolves", {timeout:2000}, async()=>{
  let calls=0,cancelled=0;
  const stream=new ReadableStream({
    start(c){c.enqueue(new Uint8Array(16385));},
    cancel(){cancelled++;return new Promise(()=>{});}
  });
  const req=new Request(base+"/v1/compile",{method:"POST",headers:{"content-type":"application/json"},body:stream,duplex:"half"});
  const r=await workerFetch(req,{},async()=>{calls++;return new Response("unexpected");});
  assert.equal(r.status,413);assert.equal(calls,0);
  assert.equal(cancelled,1);assert.equal(stream.locked,false);
});

test("wrong media type is denied without locking a stalled upload", {timeout:2000}, async()=>{
  let calls=0;
  const stream=new ReadableStream({});
  const req=new Request(base+"/v1/compile",{method:"POST",headers:{"content-type":"text/plain"},body:stream,duplex:"half"});
  const r=await workerFetch(req,{},async()=>{calls++;return new Response("unexpected");});
  assert.equal(r.status,400);
  assert.equal((await r.json()).error.code,"expected_application_json");
  assert.equal(calls,0);assert.equal(stream.locked,false);
});
