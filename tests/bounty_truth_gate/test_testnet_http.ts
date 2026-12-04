// Actual x402 middleware, synthetic supported-schemes response, denied network.
// Neither verify nor settle may be reached by an unsigned buyer.
import {HTTPFacilitatorClient} from "npm:@x402/core@2.28.0/server";
import {makeTestnetApp} from "../../services/agent-bounty-truth-gate/testnet_app.ts";
const env={AE_PAYMENT_TESTNET_ONLY:"true",AE_X402_NETWORK:"eip155:84532",AE_X402_FACILITATOR:"https://x402.org/facilitator",AE_X402_TEST_PAYEE:"0x"+"a".repeat(40),AE_X402_PRODUCTION_PAYEE:"0x"+"b".repeat(40)};
function assert(condition: unknown, message: string): asserts condition {
 if(!condition)throw new Error(message);
}
Deno.test("unsigned testnet buyer sees only isolated quote; no verification or settlement",async()=>{
 const client=new HTTPFacilitatorClient({url:env.AE_X402_FACILITATOR});
 let supported=0,verified=0,settled=0;
 client.getSupported=async()=>{
  supported++;
  return {kinds:[{x402Version:2,scheme:"exact",network:"eip155:84532"}],extensions:[],signers:{}};
 };
 client.verify=async()=>{verified++;throw Error("unexpected_verify");};
 client.settle=async()=>{settled++;throw Error("unexpected_settle");};
 const app=makeTestnetApp(env,client);
 const health=await app.request("https://example.invalid/health");
 assert(health.status===200,"health unavailable");
 const h=await health.json();
 assert(h.testnet_only===true&&h.payment_release_authorized===false,"unsafe health status");
 const quote=await app.request("https://example.invalid/testnet/sample");
 assert(quote.status===402,"unsigned request must receive a 402 challenge");
 const encoded=quote.headers.get("payment-required");
 assert(encoded,"missing x402 payment-required header");
 const q=JSON.parse(atob(encoded));
 assert(Array.isArray(q.accepts)&&q.accepts.length===1,"expected one quote");
 assert(q.accepts[0].network==="eip155:84532","wrong network");
 assert(q.accepts[0].payTo.toLowerCase()===env.AE_X402_TEST_PAYEE,"wrong payee");
 assert(q.accepts[0].amount==="5000","wrong micro-USDC amount");
 assert(supported>0&&verified===0&&settled===0,"unexpected facilitator action");
});
Deno.test("invalid mainnet config cannot construct middleware",()=>{
 let rejected=false;
 try{makeTestnetApp({...env,AE_X402_NETWORK:"eip155:8453"});}catch{rejected=true;}
 assert(rejected,"mainnet config accepted");
});
