import { createRoot } from "react-dom/client";
import { createElement as h } from "react";
import { EvidenceDashboard, matchesSyntheticVerdict } from "./pages/__dev.evidence-verification";
import { getRecoveryVerdict } from "./endpoints/__dev/recovery-verdict_GET.schema";
type Fixture = "pass" | "fail";
export default async function () {
  const mount = document.createElement("div");
  const root = createRoot(mount);
  let failure: "none" | "network" | "mismatch" = "none";
  let calls = 0;
  let release: (() => void) | null = null;
  let delay: Promise<void> | null = null;
  let fixtures: Fixture[] = [];
  const verify = async (fixture: Fixture) => {
    calls++; fixtures.push(fixture);
    if (delay) await delay;
    if (failure === "network") throw new Error("test error");
    if (failure === "mismatch") return getRecoveryVerdict("pass");
    return getRecoveryVerdict(fixture);
  };
  const wait = async (predicate: () => boolean, name: string) => {
    for(let i=0;i<100;i++) {if(predicate()) return; await new Promise(r=>setTimeout(r,40));}
    throw Error(name);
  };
  const status = () => mount.querySelector('[role="status"]')?.textContent ?? "";
  const receipt = () => mount.querySelector<HTMLAnchorElement>('a[download]');
  const click = (i:number) => (mount.querySelectorAll("button")[i] as HTMLButtonElement).click();
  const observations:string[]=[];
  try {
    root.render(h(EvidenceDashboard, {verify}));
    await wait(()=>mount.querySelectorAll("button").length===2, "buttons");
    if(receipt()||!mount.textContent?.includes("never reads or writes private history")||calls) throw Error("baseline");
    observations.push("idle without network; protected history unavailable");
    click(0);
    await wait(()=>status().startsWith("PASS"),"passing fixture");
    if(!receipt()?.getAttribute("href")?.endsWith("fixture=pass")) throw Error("pass receipt");
    const first=await fetch(receipt()!.getAttribute("href")!, {credentials:"omit",cache:"no-store"});
    const firstJSON = await first.json();
    if(!first.ok||firstJSON.schema!=="agent-economy.recovery-receipt/1"||!matchesSyntheticVerdict(firstJSON.result,"pass")) throw Error("actual passing receipt");
    observations.push("PASS and real hosted JSON receipt");
    delay=new Promise<void>(r=>{release=r;});
    click(1);
    await wait(()=>status().includes("Verifying"),"checking");
    if(receipt()||!Array.from(mount.querySelectorAll("button")).every(b=>b.disabled)) throw Error("stale UI while loading");
    observations.push("pending hides stale receipt and disables both buttons");
    release!(); delay=null;
    await wait(()=>status().startsWith("FAIL"),"negative fixture");
    if(!receipt()?.getAttribute("href")?.endsWith("fixture=fail")) throw Error("fail receipt");
    const second=await fetch(receipt()!.getAttribute("href")!, {credentials:"omit",cache:"no-store"});
    const secondJSON=await second.json();
    if(!second.ok||secondJSON.schema!=="agent-economy.recovery-receipt/1"||!matchesSyntheticVerdict(secondJSON.result,"fail")) throw Error("actual failing receipt");
    observations.push("FAIL for missed repair and real hosted JSON receipt");
    failure="mismatch"; click(1);
    await wait(()=>status().includes("unavailable"),"mismatch should fail closed");
    if(receipt()) throw Error("stale receipt after mismatch");
    observations.push("mismatched fixture fails closed");
    failure="none"; click(0);
    await wait(()=>status().startsWith("PASS"),"recovery after mismatch");
    failure="network"; click(1);
    await wait(()=>status().includes("unavailable"),"network error");
    if(receipt()||calls!==5||fixtures.join(",")!=="pass,fail,fail,pass,fail") throw Error("stale receipt after network error");
    observations.push("network error clears prior result");
    return JSON.stringify({pass:true, observations});
  } finally {root.unmount();}
}
