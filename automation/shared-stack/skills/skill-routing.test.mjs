import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {route,tasks} from "./skill-routing.mjs";
const catalog=JSON.parse(readFileSync(new URL("./aseri-skills-engine-100.json",import.meta.url),"utf8"));
const copy=x=>JSON.parse(JSON.stringify(x));
function validRoutes(rows){
 return rows.length===100 && new Set(rows.map(x=>x.id)).size===100 && rows.every(x=>JSON.stringify(x.projects)===JSON.stringify(["AEONOMY","Aseri Systems"])&&x.mode==="review_only"&&x.status==="routed_not_executed"&&x.externalExecution===false&&x.spend===false&&x.productionWrite===false&&x.requires.length===4)
}
const cases=[
  ["third business",x=>x.businesses.push("Other")],
  ["wrong project",x=>x.businesses[0]="Other"],
  ["swapped projects",x=>x.businesses.reverse()],
  ["paid actions",x=>x.constraints.spend=true],
  ["automatic install",x=>x.constraints.automatic_install=true],
  ["production write",x=>x.constraints.production_writes=true],
  ["external outreach",x=>x.constraints.external_outreach=true],
  ["unknown cost",x=>x.constraints.unknown_cost="allow"],
  ["missing constraints",x=>delete x.constraints],
  ["forged id",x=>x.skills[0].id="untrusted/skill"],
  ["wrong repository",x=>x.skills[0].repository="untrusted/repo"],
  ["wrong path",x=>x.skills[0].path="../../secret"],
  ["wrong category",x=>x.skills[0].category="untrusted"],
  ["duplicate name",x=>x.skills[1].name=x.skills[0].name],
  ["duplicate id",x=>x.skills[1].id=x.skills[0].id],
  ["activated skill",x=>x.skills[0].enabled=true],
  ["pinned without review",x=>x.skills[0].revision="abcdef"],
  ["wrong status",x=>x.skills[0].status="installed"],
  ["wrong priority",x=>x.skills[0].priority="auto-run"],
  ["wrong schema",x=>x.schema="other"],
  ["wrong catalog status",x=>x.status="installed"],
  ["missing skill",x=>x.skills.pop()],
  ["null entry",x=>x.skills[0]=null]
];
const badTasks=[
  ["missing task",x=>delete x["ab-testing"]],
  ["empty task",x=>x["ab-testing"]="  "],
  ["nonstring task",x=>x["ab-testing"]=42]
];
test("100 bounded routes",()=>assert.ok(validRoutes(route(catalog,tasks))));
for(const [name,mutate] of cases)test(name,()=>{const x=copy(catalog);mutate(x);assert.throws(()=>route(x,tasks));});
for(const [name,mutate] of badTasks)test(name,()=>{const x=copy(tasks);mutate(x);assert.throws(()=>route(catalog,x));});
test("independent route scopes",()=>{const rows=route(catalog,tasks);rows[0].projects.push("Other");assert.equal(rows[1].projects.length,2);assert.equal(catalog.businesses.length,2);});
