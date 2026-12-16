import { buildControlReport } from "./control.mjs";
function runChecks(build) {
  const project=()=>({indexedPages:1,discoveredNotIndexedPages:0,savedKeywordCandidates:5000,search:{start:"2026-01-01",end:"2026-01-02",impressions:null,clicks:null,queryTop10Count:null},commerce:{verifiedPaidOrders:null,receivedRevenueCents:null},releaseGate:"open"});
  const fixture=()=>({schema:"aseri-control-input/1",dataMode:"synthetic",asOf:"2026-01-03",projects:{"agent-economy-os":project(),"aseri-systems":{...project(),releaseGate:"not_applicable"}}});
  const verify=(name,fn)=>{if(!fn())throw new Error(name);return name;};
  const reject=(change)=>{const x=fixture();change(x);try{build(x);return false}catch(e){return e instanceof TypeError}};
  const a="agent-economy-os",b="aseri-systems";
  return [
    verify("unknown values remain null",()=>build(fixture()).projects[a].commerce.receivedRevenueCents===null),
    verify("candidate keywords not ranks",()=>build(fixture()).projects[a].rankingClaim==="unknown"),
    verify("projects remain independent",()=>{let x=fixture();x.projects[b].indexedPages=0;return build(x).projects[b].nextReview!==build(x).projects[a].nextReview}),
    verify("zero is preserved",()=>{let x=fixture();x.projects[a].commerce.verifiedPaidOrders=0;return build(x).projects[a].commerce.verifiedPaidOrders===0}),
    verify("reject clicks above impressions",()=>reject(x=>{x.projects[a].search.impressions=1;x.projects[a].search.clicks=2})),
    verify("reject top queries with zero impressions",()=>reject(x=>Object.assign(x.projects[a].search,{impressions:0,queryTop10Count:1}))),
    verify("reject more distinct top queries than impressions",()=>reject(x=>Object.assign(x.projects[b].search,{impressions:2,queryTop10Count:3}))),
    verify("one impression per reported query is possible",()=>{const x=fixture();Object.assign(x.projects[a].search,{impressions:2,queryTop10Count:2});return build(x).projects[a].search.queryTop10Count===2}),
    verify("hidden query rows remain unknown even with impressions",()=>{const x=fixture();x.projects[b].search.impressions=3;return build(x).projects[b].rankingClaim==="unknown"}),
    verify("no query inference when totals are unavailable",()=>{const x=fixture();x.projects[a].search.queryTop10Count=2;return build(x).projects[a].search.impressions===null}),
    verify("reject negative counts",()=>reject(x=>x.projects[b].indexedPages=-1)),
    verify("reject future observation",()=>reject(x=>x.projects[a].search.end="2026-01-04")),
    verify("reject invalid date",()=>reject(x=>x.asOf="2026-02-31")),
    verify("reject extra project",()=>reject(x=>x.projects.extra=project())),
    verify("reject embedded data",()=>reject(x=>x.projects[a].customerEmail="synthetic@example.invalid")),
    verify("closed gate is not authorization",()=>{let x=fixture();x.projects[a].releaseGate="closed";return Object.values(build(x).authorization).every(v=>v===false)}),
    verify("recommend conversion review only with clicks and observed zero orders",()=>{let x=fixture();Object.assign(x.projects[b].search,{impressions:10,clicks:1,queryTop10Count:1});x.projects[b].commerce.verifiedPaidOrders=0;return build(x).projects[b].nextReview==="review_conversion_path"}),
    verify("synthetic mode stays labeled",()=>build(fixture()).dataMode==="synthetic")
  ];
}
for (const name of runChecks(buildControlReport)) console.log("PASS "+name);
