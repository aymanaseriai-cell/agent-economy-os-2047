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

// Deliberately invalid fixture signature: this is NOT a real payment authorization.
// All facilitator methods are replaced with in-memory mocks and CI denies network access.
// These tests exercise middleware response handling, not cryptographic or chain verification.
const fixturePayer="0x"+"c".repeat(40);
const fixtureTx="0x"+"d".repeat(64);
async function rehearseSettlement(mode:"success"|"verify_rejected"|"settle_rejected"){
 const client=new HTTPFacilitatorClient({url:env.AE_X402_FACILITATOR});
 let verified=0,settled=0;
 client.getSupported=async()=>({kinds:[{x402Version:2,scheme:"exact",network:"eip155:84532"}],extensions:[],signers:{}});
 client.verify=async()=>{
  verified++;
  return mode==="verify_rejected"
   ?{isValid:false,invalidReason:"fixture_verification_rejected",payer:fixturePayer}
   :{isValid:true,payer:fixturePayer};
 };
 client.settle=async()=>{
  settled++;
  return {success:mode==="success",transaction:mode==="success"?fixtureTx:"",network:"eip155:84532",payer:fixturePayer,...(mode==="settle_rejected"?{errorReason:"fixture_settlement_rejected"}:{})};
 };
 const app=makeTestnetApp(env,client);
 const url="https://example.invalid/testnet/sample";
 const challenge=await app.request(url);
 assert(challenge.status===402,"fixture must begin with unsigned challenge");
 const encoded=challenge.headers.get("payment-required");
 assert(encoded,"fixture challenge missing");
 const q=JSON.parse(atob(encoded));
 const accepted=q.accepts[0];
 const payload={x402Version:2,resource:q.resource,accepted,payload:{signature:"0x"+"0".repeat(130),authorization:{from:fixturePayer,to:accepted.payTo,value:accepted.amount,validAfter:"0",validBefore:"1",nonce:"0x"+"0".repeat(64)}}};
 const response=await app.request(url,{headers:{"PAYMENT-SIGNATURE":btoa(JSON.stringify(payload))}});
 return {response,verified,settled};
}
Deno.test("mock successful settlement returns only synthetic service and no commercial revenue",async()=>{
 const {response,verified,settled}=await rehearseSettlement("success");
 assert(response.status===200,"mock settlement should return success");
 assert(verified===1&&settled===1,"expected exactly one mock verify and settle");
 const receipt=response.headers.get("payment-response");
 assert(receipt,"missing mock settlement response");
 const r=JSON.parse(atob(receipt));
 assert(r.success===true&&r.transaction===fixtureTx&&r.network==="eip155:84532","unexpected mock receipt");
 const body=await response.json();
 assert(body.synthetic===true&&body.testnet_only===true&&body.commercial_revenue===false&&body.payment_release_authorized===false,"synthetic result must never authorize release");
});
Deno.test("mock verification rejection cannot invoke settlement",async()=>{
 const {response,verified,settled}=await rehearseSettlement("verify_rejected");
 assert(response.status===402,"verification rejection must not return paid service");
 assert(verified===1&&settled===0,"rejected verification reached settlement");
});
Deno.test("mock settlement rejection cannot deliver a successful paid response",async()=>{
 const {response,verified,settled}=await rehearseSettlement("settle_rejected");
 assert(response.status>=400,"settlement rejection returned successful service");
 assert(verified===1&&settled===1,"expected one mocked settlement attempt");
});
