import { timingSafeEqual } from "node:crypto";
const eq=(a:string,b:string)=>{const x=new TextEncoder().encode(a),y=new TextEncoder().encode(b);return y.length>0&&x.length===y.length&&timingSafeEqual(x,y)};
Deno.serve(async (req: Request) => {
 const reply=(status:number,body:unknown)=>new Response(JSON.stringify(body),{status,headers:{"Content-Type":"application/json","Cache-Control":"no-store"}});
 // The database admin key is server-only and never authorizes intake callers.
 let modern="";try{const value=JSON.parse(Deno.env.get("SUPABASE_SECRET_KEYS")||"{}").default;if(typeof value==="string"&&value.startsWith("sb_secret_"))modern=value;}catch{}
 const caller=Deno.env.get("ENTERPRISE_INQUIRY_CALLER_TOKEN")||"";
 // Dedicated random 256-bit token; never reuse a provider API key.
 const presented=req.headers.get("x-enterprise-intake-token")||"";
 if(!/^[0-9a-f]{64}$/.test(caller)||!eq(presented,caller))return reply(403,{error:"forbidden"});
 if(req.method!=="POST")return reply(405,{error:"method_not_allowed"});
 const url=Deno.env.get("SUPABASE_URL"),key=modern;
 if(!url||!key)return reply(503,{error:"unavailable"});
 let v;
 try {
  const maxBytes=8192;
  const bytes=new Uint8Array(maxBytes);
  let size=0;
  const reader=req.body?.getReader();
  if(reader){
   let timer: ReturnType<typeof setTimeout>|undefined, onAbort:()=>void=()=>{}, complete=false;
   const expires=Date.now()+5000;
   const deadline=new Promise<never>((_,reject)=>{
    timer=setTimeout(()=>reject(new Error("body_timeout")),5000);
    onAbort=()=>reject(new Error("body_aborted"));
    req.signal.addEventListener("abort",onAbort,{once:true});
   });
   try {
    while(true){
     if(req.signal.aborted)return reply(408,{error:"body_aborted"});
     if(Date.now()>=expires)return reply(408,{error:"body_timeout"});
     const {done,value}=await Promise.race([reader.read(),deadline]);
     if(done){complete=true;break;}
     if(value.byteLength>maxBytes-size)return reply(413,{error:"too_large"});
     bytes.set(value,size);
     size+=value.byteLength;
    }
   } catch(e) {
    if(e instanceof Error&&(e.message==="body_timeout"||e.message==="body_aborted"))
     return reply(408,{error:e.message});
    return reply(400,{error:"invalid_request"});
   } finally {
    clearTimeout(timer);
    req.signal.removeEventListener("abort",onAbort);
    if(!complete){try{void reader.cancel().catch(()=>{});}catch{}}
    reader.releaseLock();
   }
  }
  v=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(bytes.subarray(0,size)));
 }catch{return reply(400,{error:"invalid_request"});}
 const valid=(x:unknown,min:number,max:number)=>typeof x==="string"&&x.trim().length>=min&&x.trim().length<=max;
 if(!v||v.website||v.consent_for_reply!==true||!valid(v.organization,2,120)||!valid(v.contact_email,3,254)||!/^\S+@\S+\.\S+$/.test(v.contact_email.trim())||!valid(v.use_case,30,1000)||!["agent_builder","marketplace","fintech","wallet_provider","strategic_buyer","technology_partner","other"].includes(v.buyer_type)||!["exploring","1-99","100-999","1000+"].includes(v.agent_volume_band))return reply(422,{error:"invalid_input"});
 const row={organization:v.organization.trim(),contact_email:v.contact_email.trim().toLowerCase(),buyer_type:v.buyer_type,agent_volume_band:v.agent_volume_band,use_case:v.use_case.trim(),consent_for_reply:true};
 const storageAbort=new AbortController();
 let storageTimer:ReturnType<typeof setTimeout>|undefined;
 let stopStorage:()=>void=()=>{};
 const storageDeadline=new Promise<never>((_,reject)=>{
  storageTimer=setTimeout(()=>{reject(new Error("storage_timeout"));storageAbort.abort();},5000);
  stopStorage=()=>{reject(new Error("storage_aborted"));storageAbort.abort();};
  req.signal.addEventListener("abort",stopStorage,{once:true});
 });
 try{
  if(req.signal.aborted)return reply(503,{error:"storage_unavailable"});
  const operation=async()=>{
   const headers:Record<string,string>={apikey:key,"Content-Type":"application/json",Prefer:"return=minimal"};
   const r=await fetch(url+"/rest/v1/enterprise_inquiries",{method:"POST",headers,body:JSON.stringify(row),signal:storageAbort.signal,redirect:"error"});
   if(r.ok){void r.body?.cancel().catch(()=>{});return reply(202,{status:"accepted_if_new"});}
   const e=await r.json().catch(()=>({}));
   if(e.code==="23505")return reply(202,{status:"accepted_if_new"});
   if(e.code==="P0001"&&e.message==="inquiry rate exceeded")return reply(429,{error:"rate_limited"});
   return reply(503,{error:"storage_unavailable"});
  };
  return await Promise.race([operation(),storageDeadline]);
 }catch{return reply(503,{error:"storage_unavailable"});}
 finally{clearTimeout(storageTimer);req.signal.removeEventListener("abort",stopStorage);}
});