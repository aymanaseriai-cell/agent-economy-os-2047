import test from "node:test";
import assert from "node:assert/strict";
import {heldHandler} from "../../services/agent-bounty-truth-gate/held_handler.mjs";
const base="https://example.invalid/functions/v1/agent-bounty-truth-gate";
const request=(p,init={})=>heldHandler(new Request(base+p,init));
const publicPaths=["/","/health","/.well-known/agent.json","/.well-known/x402","/.well-known/x402-service.json","/catalog.json","/openapi.json","/skill.md","/api/v1/demo"];
test("all public discovery surfaces omit old and new wallet addresses and payment challenges",async()=>{
 for(const p of publicPaths){const res=request(p);assert.equal(res.status,200,p);const raw=await res.text();assert.doesNotMatch(raw,/0x[0-9a-f]{40}/i,p);assert.equal(res.headers.has("payment-required"),false);assert.equal(res.headers.has("payment-response"),false);assert.equal(res.headers.get("cache-control"),"no-store");}
});
test("buyer attempting checkout receives hold instead of 402",async()=>{
 for(const p of ["/api/v1/audit","/api/v1/audit?issue=https%3A%2F%2Fgithub.com%2Fo%2Fr%2Fissues%2F1"]){const res=request(p);assert.equal(res.status,503);const body=await res.json();assert.equal(body.payment_release_authorized,false);assert.equal(body.paid_route_enabled,false);assert.equal(res.headers.has("payment-required"),false);}
});
test("submitted signature cannot unlock held service",async()=>{const res=request("/api/v1/audit",{headers:{"PAYMENT-SIGNATURE":"synthetic"}});assert.equal(res.status,503);assert.equal(res.headers.has("payment-response"),false);});
test("discovery explicitly offers no paid tools",async()=>{for(const p of ["/.well-known/x402","/.well-known/x402-service.json"]){assert.deepEqual((await request(p).json()).resources,[]);}assert.deepEqual((await request("/catalog.json").json()).tools,[]);assert.equal((await request("/.well-known/agent.json").json()).paid,false);});
test("OpenAPI only lists free demo",async()=>{assert.deepEqual(Object.keys((await request("/openapi.json").json()).paths),["/api/v1/demo"]);});
test("free demo remains available and synthetic",async()=>{const x=await request("/api/v1/demo").json();assert.equal(x.synthetic,true);assert.equal(x.paid_request,false);assert.equal(x.verified_bounty,false);});
test("alternate mounting prefixes cannot bypass hold",()=>{for(const p of ["/api/v1/audit","/agent-bounty-truth-gate/api/v1/audit","/functions/v1/agent-bounty-truth-gate/api/v1/audit"]){assert.equal(heldHandler(new Request("https://example.invalid"+p)).status,503);}});
test("unsupported method and path cannot access paid work",()=>{assert.equal(request("/api/v1/audit",{method:"POST"}).status,405);assert.equal(request("/unknown").status,404);assert.equal(request("/api/v1/audit",{method:"OPTIONS"}).status,204);});
