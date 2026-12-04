// Review candidate: explicit commercial hold. No payment SDK, facilitator or wallet.
import {analyzeGithubIssue,syntheticExample,VERSION} from "./core.mjs";
const NAME="agent-bounty-truth-gate";
const HOLD={paid_route_enabled:false,payment_release_authorized:false,
  end_to_end_paid_settlement_tested:false};
const headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff",
 "Access-Control-Allow-Origin":"*","Access-Control-Allow-Methods":"GET,OPTIONS"};
const json=(value,status=200,extra={})=>new Response(JSON.stringify(value),
 {status,headers:{...headers,"Content-Type":"application/json; charset=utf-8",...extra}});
export function heldHandler(req){
 const u=new URL(req.url);
 let path=u.pathname;
 for(const prefix of ["/functions/v1/"+NAME,"/"+NAME]){
  if(path===prefix||path.startsWith(prefix+"/")){path=path.slice(prefix.length)||"/";break;}
 }
 if(req.method==="OPTIONS")return new Response(null,{status:204,headers});
 if(req.method!=="GET")return json({error:"method_not_allowed",...HOLD},405,{Allow:"GET, OPTIONS"});
 if(path==="/api/v1/audit")return json({ok:false,error:"payment_temporarily_unavailable",
  message:"Do not submit payment or use legacy checkout links.",...HOLD},503);
 if(path==="/api/v1/demo")return json({...analyzeGithubIssue(syntheticExample()),
  ok:true,synthetic:true,paid_request:false,verified_bounty:false,...HOLD});
 if(path==="/health")return json({ok:true,name:NAME,version:VERSION,mode:"free_demo_only",...HOLD});
 if(path==="/")return json({name:NAME,version:VERSION,mode:"free_demo_only",free_demo:"/api/v1/demo",...HOLD});
 if(path==="/.well-known/x402")return json({resources:[],...HOLD});
 if(path==="/.well-known/x402-service.json")return json({name:NAME,resources:[],...HOLD});
 if(path==="/.well-known/agent.json")return json({name:NAME,paid:false,mode:"free_demo_only",...HOLD});
 if(path==="/catalog.json")return json({tools:[],...HOLD});
 if(path==="/openapi.json")return json({openapi:"3.1.0",info:{title:NAME,version:"0.1.0"},
  paths:{"/api/v1/demo":{get:{summary:"Free synthetic demonstration",responses:{"200":{description:"Illustrative report"}}}}},...HOLD});
 if(path==="/skill.md")return new Response("# BountyTruth\nFree synthetic demonstration only. Paid service unavailable. Do not pay legacy routes.\n",
  {headers:{...headers,"Content-Type":"text/markdown; charset=utf-8"}});
 return json({error:"not_found",...HOLD},404);
}
