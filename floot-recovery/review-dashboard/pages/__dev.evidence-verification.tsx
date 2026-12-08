import React, { createElement as h, useRef, useState } from "react";
import { Button } from "../components/Button";
import { getRecoveryVerdict, type OutputType } from "../endpoints/__dev/recovery-verdict_GET.schema";

type Fixture = "pass" | "fail";
type View =
  | { phase: "idle" | "unavailable" }
  | { phase: "checking"; fixture: Fixture }
  | { phase: "result"; fixture: Fixture; verdict: OutputType };
const expectedPolicy = "ae7d7d0a4f151cd4e6751b035e945ea0559917aa5afa08413dad1fc3bc992b38";
const checkIds = ["edit", "reconstruct", "repair"] as const;
const negatives = ["executionVerified", "provenanceVerified", "buyerIdentityVerified", "freshnessVerified", "paymentVerified"] as const;

export function matchesSyntheticVerdict(value: unknown, fixture: Fixture): value is OutputType {
  if (!value || typeof value !== "object") return false;
  const v = value as Record<string, unknown>;
  const checks = v.checks;
  if (v.scope !== "bundled-synthetic-only" || v.fixture !== fixture ||
      v.passed !== (fixture === "pass") || v.policySha256 !== expectedPolicy ||
      typeof v.artifactSha256 !== "string" || !/^[a-f0-9]{64}$/.test(v.artifactSha256) ||
      !negatives.every(key => v[key] === false) || !Array.isArray(checks) || checks.length !== checkIds.length) return false;
  // Check the fixed fixture contract, not any receipt supplied by a visitor.
  return checkIds.every((id, i) => {
    const expected = fixture === "fail" && id === "repair" ? "skipped" : "passed";
    return checks[i]?.id === id && checks[i]?.observed === expected && checks[i]?.passed === (expected === "passed");
  });
}

export function EvidenceDashboard({verify = getRecoveryVerdict}: {
  verify?: (fixture: Fixture) => Promise<unknown>;
}) {
  const [view, setView] = useState<View>({phase: "idle"});
  const busy = useRef(false);
  async function run(fixture: Fixture) {
    if (busy.current) return;
    busy.current = true;
    setView({phase: "checking", fixture});
    try {
      const verdict = await verify(fixture);
      setView(matchesSyntheticVerdict(verdict, fixture) ? {phase: "result", fixture, verdict} : {phase: "unavailable"});
    } catch {
      setView({phase: "unavailable"});
    } finally {
      busy.current = false;
    }
  }
  const pending = view.phase === "checking";
  const result = view.phase === "result" ? view.verdict : null;
  const status = pending ? "Verifying the bundled fixture…" :
    view.phase === "unavailable" ? "Check unavailable. No verified result to display. Try again." :
    result ? (result.passed ? "PASS: synthetic fixture" : "FAIL: required repair check was skipped") :
    "Choose a bundled fixture.";
  return h("main", {style:{maxWidth:760,margin:"auto",padding:"48px 24px",lineHeight:1.6,overflowWrap:"anywhere"}},
    h("title", null, "Buyer Gate evidence workspace | Floot Recovery Preview"),
    h("a", {href:"/dashboard"}, "← Recovery dashboard"),
    h("p", null, "RECOVERY PREVIEW · SYNTHETIC DATA ONLY"),
    h("h1", null, "Buyer Gate evidence workspace"),
    h("section", {"aria-labelledby":"synthetic-heading"},
      h("h2", {id:"synthetic-heading"}, "Bundled fixture checks"),
      h("p", null, "Run a hosted check of the fixed fictional GitHub fixtures. No client records, uploads, or Supabase writes."),
      h("div", {style:{display:"flex",gap:12,flexWrap:"wrap"}},
        h(Button, {disabled:pending,onClick:()=>void run("pass")}, "Verify complete matrix"),
        h(Button, {disabled:pending,variant:"outline",onClick:()=>void run("fail")}, "Verify skipped repair")),
      h("p", {role:"status"}, status),
      result && h("div", null,
        h("ul", null, result.checks.map(c => h("li",{key:c.id}, `${c.id}: ${c.observed} (${c.passed ? "PASS" : "FAIL"})`))),
        h("p", null, "Policy SHA-256: ", h("code", null,result.policySha256)),
        h("p", null, "Artifact SHA-256: ", h("code", null,result.artifactSha256)),
        h("a", {download:`buyer-gate-${result.fixture}.json`,href:`/_api/__dev/recovery-receipt?fixture=${result.fixture}`}, "Download synthetic receipt (JSON)")),
      h("p", null, "Checks declarations and digests; this does not verify execution, identity, provenance, freshness, or payment.")),
    h("section", {"aria-labelledby":"history-heading",style:{marginTop:32,borderTop:"1px solid var(--border)",paddingTop:18}},
      h("h2", {id:"history-heading"}, "Protected receipt history"),
      h("p", null, "Not connected in this preview dashboard. The synthetic receipt is a fixture result, not a saved account record. This page never reads or writes private history.")));
}

export default EvidenceDashboard;
