import React from "react";
const repo="https://github.com/aymanaseriai-cell/agent-economy-os-2047";
export default function StrategicRoadmap(){
return <main style={{maxWidth:1000,margin:"auto",padding:"48px 24px",lineHeight:1.7}}>
<title>Strategic roadmap | Agent Economy OS 2047</title>
<a href="/">← Home</a><p style={{color:"var(--primary)",letterSpacing:2}}>RECOVERY PREVIEW · 2027–2029</p>
<h1>Strategic roadmap</h1><p>Proposed milestones, not achieved results or revenue guarantees. The canonical roadmap is maintained on GitHub Pages.</p>
{[{year:"2027",title:"Validate",items:["Secure the release and recovery path","Validate Buyer Gate with consenting external users","Establish repeatable integration and lawful billing"]},{year:"2028",title:"Scale",items:["Standardize verification integrations","Expand partner distribution where demand is demonstrated","Improve operational reliability and evidence portability"]},{year:"2029",title:"Extend",items:["Evaluate interoperable agent evidence standards","Expand verified use cases based on measured adoption","Maintain security, recovery and sustainable unit economics"]}].map(x=><section key={x.year} style={{border:"1px solid var(--border)",borderRadius:12,padding:24,margin:"20px 0",background:"var(--surface)"}}><h2>{x.year} — {x.title}</h2><ul>{x.items.map(i=><li key={i}>{i}</li>)}</ul></section>)}
<p><a href="https://aymanaseriai-cell.github.io/agent-economy-os-2047/#strategic-roadmap" target="_blank" rel="noreferrer">Canonical strategic roadmap ↗</a></p><p><a href={repo+"/issues/98"} target="_blank" rel="noreferrer">Release gate ↗</a></p></main>;
}