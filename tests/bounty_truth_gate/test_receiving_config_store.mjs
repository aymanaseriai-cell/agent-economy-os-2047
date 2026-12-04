import test from "node:test";
import assert from "node:assert/strict";
import {checkReceivingConfigStore as check} from "../../services/agent-bounty-truth-gate/receiving_config_store.mjs";
const ref="abcdefghijklmnopqrst", payee="0x"+"ab".repeat(20), secret="sb_secret_synthetic_fixture_only";
const row={id:"primary",chain_id:8453,asset:"USDC",address:payee,enabled:true};
const opts={projectRef:ref,approvedProjectRef:ref,approvedPayee:payee,serverSecret:secret};
const json=(x,status=200)=>new Response(JSON.stringify(x),{status});
const reject=(result,reason)=>{assert.deepEqual(result,{ready:false,payment_release_authorized:false,reason});};
test("only fixed server-side GET; result cannot authorize payment",async()=>{
 let calls=0;
 const result=await check({...opts,fetcher:async(url,init)=>{
 calls++;const u=new URL(url);assert.equal(u.origin,"https://"+ref+".supabase.co");
 assert.equal(u.pathname,"/rest/v1/payment_receiving_config");
 assert.equal(u.searchParams.get("id"),"eq.primary");assert.equal(u.searchParams.get("limit"),"2");
 assert.equal(init.method,"GET");assert.equal(init.redirect,"error");assert.equal(init.headers.apikey,secret);
 assert.equal(init.headers.authorization,undefined);return json([row]);}});
 assert.equal(calls,1);assert.deepEqual(result,{ready:true,payment_release_authorized:false,reason:"configuration_match_only"});
});
test("wrong project or missing independent approval never fetches",async()=>{for(const overrides of [{projectRef:"bad"},{approvedProjectRef:null},{projectRef:"a".repeat(20)}])reject(await check({...opts,...overrides,fetcher:()=>assert.fail("unexpected fetch")}),"unverified_project");});
test("missing or zero payee never fetches",async()=>{for(const approvedPayee of [null,"0x"+"0".repeat(40)])reject(await check({...opts,approvedPayee,fetcher:()=>assert.fail("unexpected fetch")}),"unverified_payee");});
test("missing or browser key never fetches",async()=>{for(const serverSecret of [null,"sb_publishable_fixture","bad"])reject(await check({...opts,serverSecret,fetcher:()=>assert.fail("unexpected fetch")}),"missing_server_secret");});
test("failed, malformed and oversized responses fail closed",async()=>{for(const response of [json({},403),new Response("not-json"),new Response("x".repeat(4097)),new Response(null)])reject(await check({...opts,fetcher:async()=>response}),"configuration_store_unavailable");});
test("network errors are not returned or logged",async()=>{const result=await check({...opts,fetcher:async()=>{throw Error(secret);}});reject(result,"configuration_store_unavailable");assert.ok(!JSON.stringify(result).includes(secret));});
test("empty, duplicate or nonarray rows fail closed",async()=>{for(const value of [[],[row,row],row])reject(await check({...opts,fetcher:async()=>json(value)}),"configuration_row_not_unique");});
test("valid read cannot override disabled or mismatched configuration",async()=>{for(const [r,reason] of [[{...row,enabled:false},"disabled_or_missing_config"],[{...row,address:"0x"+"12".repeat(20)},"payee_mismatch"],[{...row,chain_id:1},"wrong_asset_or_network"]])reject(await check({...opts,fetcher:async()=>json([r])}),reason);});
