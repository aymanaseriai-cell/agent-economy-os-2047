import { timingSafeEqual } from "node:crypto";
const eq=(a:string,b:string)=>{const x=new TextEncoder().encode(a),y=new TextEncoder().encode(b);return y.length>0&&x.length===y.length&&timingSafeEqual(x,y)};
Deno.serve(async (req: Request) => {
 const reply=(status:number,body:unknown)=>new Response(JSON.stringify(body),{status,headers:{"Content-Type":"application/json","Cache-Control":"no-store"}});
 const legacy=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")||"";
 let modern="";try{const value=JSON.parse(Deno.env.get("SUPABASE_SECRET_KEYS")||"{}").default;if(typeof value==="string")modern=value;}catch{}
 const api=req.headers.get("apikey")||"", bearer=req.headers.get("Authorization")||"";
 if(!(eq(api,modern)||eq(api,legacy)||(legacy&&eq(bearer,"Bearer "+legacy))))return reply(403,{error:"forbidden"});
 if(req.method!=="POST")return reply(405,{error:"method_not_allowed"});
 const url=Deno.env.get("SUPABASE_URL"),key=modern||legacy;
 if(!url||!key)return reply(503,{error:"unavailable"});
 let v;
 try {
  const maxBytes=8192;
  const bytes=new Uint8Array(maxBytes);
  let size=0;
  const reader=req.body?.getReader();
  if(reader){
   try {
    while(true){
     const {done,value}=await reader.read();
     if(done)break;
     if(value.byteLength>maxBytes-size){
      void reader.cancel().catch(()=>{});
      return reply(413,{error:"too_large"});
     }
     bytes.set(value,size);
     size+=value.byteLength;
    }
   } finally {reader.releaseLock();}
  }
  v=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(bytes.subarray(0,size)));
 }catch{return reply(400,{error:"invalid_request"});}
 const valid=(x:unknown,min:number,max:number)=>typeof x==="string"&&x.trim().length>=min&&x.trim().length<=max;
 if(!v||v.website||v.consent_for_reply!==true||!valid(v.organization,2,120)||!valid(v.contact_email,3,254)||!/^\S+@\S+\.\S+$/.test(v.contact_email.trim())||!valid(v.use_case,30,1000)||!["agent_builder","marketplace","fintech","wallet_provider","strategic_buyer","technology_partner","other"].includes(v.buyer_type)||!["exploring","1-99","100-999","1000+"].includes(v.agent_volume_band))return reply(422,{error:"invalid_input"});
 const row={organization:v.organization.trim(),contact_email:v.contact_email.trim().toLowerCase(),buyer_type:v.buyer_type,agent_volume_band:v.agent_volume_band,use_case:v.use_case.trim(),consent_for_reply:true};
 try{const headers:Record<string,string>={apikey:key,"Content-Type":"application/json",Prefer:"return=minimal"};if(!modern)headers.Authorization="Bearer "+key;
 const r=await fetch(url+"/rest/v1/enterprise_inquiries",{method:"POST",headers,body:JSON.stringify(row)});
 if(r.ok)return reply(202,{status:"accepted_if_new"});
 const e=await r.json().catch(()=>({}));
 if(e.code==="23505")return reply(202,{status:"accepted_if_new"});
 if(e.code==="P0001"&&e.message==="inquiry rate exceeded")return reply(429,{error:"rate_limited"});
 return reply(503,{error:"storage_unavailable"});
 }catch{return reply(503,{error:"storage_unavailable"});}
});