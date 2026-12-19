// Synthetic discussion fixture only. No network, queue, retry, or Buyer Gate runtime is invoked.
// origin === 'queue' models separately verified provenance; an untrusted JSON property is not proof.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const context={scope:'demo-tenant',queue:'demo-receipts',request:'req-A'};
const B={origin:'queue',scope:'demo-tenant',queue:'demo-receipts',request:'req-B',job:'job-42'};
const link={origin:'queue',scope:'demo-tenant',queue:'demo-receipts',original:'req-A',alias:'req-B',job:'job-42',relation:'deduplicated-into'};
function evaluate(c,entries,links){
 const scoped=x=>x.origin==='queue'&&x.scope===c.scope&&x.queue===c.queue;
 const valid=x=>typeof x==='string'&&x.trim().length>0;
 if(![c.scope,c.queue,c.request].every(valid))return 'UNKNOWN';
 if(entries.some(x=>scoped(x)&&![x.request,x.job].every(valid)))return 'UNKNOWN';
 if(links.some(x=>scoped(x)&&x.original===c.request&&['alias-of','deduplicated-into'].includes(x.relation)&&![x.alias,x.job].every(valid)))return 'UNKNOWN';
 const same=entries.filter(x=>scoped(x)&&x.request===c.request).map(x=>x.job);
 const bound=links.filter(x=>scoped(x)&&x.original===c.request&&['alias-of','deduplicated-into'].includes(x.relation));
 const all=new Set([...same,...bound.map(x=>x.job)]);
 if(all.size!==1)return 'UNKNOWN';
 const id=[...all][0];
 // Any contradictory receipt for a bound alias makes the queue result uncertain.
 const aliases=new Set(bound.map(l=>l.alias));
 if(entries.some(e=>scoped(e)&&aliases.has(e.request)&&e.job!==id)) return 'UNKNOWN';
 if(!same.includes(id)&&!bound.some(l=>entries.some(e=>scoped(e)&&e.request===l.alias&&e.job===l.job))) return 'UNKNOWN';
 return 'QUEUED';
}
const cases=[
 ['Missing job on same-ID receipt',[{...B,request:'req-A',job:undefined}],[],'UNKNOWN'],
 ['Missing alias and receipt request',[{...B,request:undefined}],[{...link,alias:undefined}],'UNKNOWN'],
 ['Blank queue job',[{...B,request:'req-A',job:'  '}],[],'UNKNOWN'],
 ['Exact queue receipt',[{...B,request:'req-A'}],[],'QUEUED'],
 ['Different ID and only a timeout',[B],[],'UNKNOWN'],
 ['Queue binds both through deduplication',[B],[link],'QUEUED'],
 ['Untrusted caller asserts alias',[B],[{...link,origin:'caller'}],'UNKNOWN'],
 ['Queue says merely related',[B],[{...link,relation:'related'}],'UNKNOWN'],
 ['Wrong tenant',[B],[{...link,scope:'other'}],'UNKNOWN'],
 ['Conflicting authoritative mappings',[B,{...B,request:'req-C',job:'job-99'}],[link,{...link,alias:'req-C',job:'job-99'}],'UNKNOWN'],
 ['Alias points at job different from receipt',[B],[{...link,job:'job-99'}],'UNKNOWN']
];
for (const [name,rows,l,want] of cases) test(name,()=>assert.equal(evaluate(context,rows,l),want));

const conflict={...B,job:'job-99'};
for(const [name,rows,want] of [
 ['conflict last',[B,conflict],'UNKNOWN'],
 ['conflict first',[conflict,B],'UNKNOWN'],
 ['direct receipt cannot mask conflict',[{...B,request:context.request},conflict],'UNKNOWN'],
 ['identical replay',[B,{...B}],'QUEUED'],
 ['different queue',[B,{...conflict,queue:'other'}],'QUEUED'],
 ['different tenant',[B,{...conflict,scope:'other'}],'QUEUED'],
 ['untrusted conflict',[B,{...conflict,origin:'caller'}],'QUEUED']
]) test(name,()=>assert.equal(evaluate(context,rows,[link]),want));
