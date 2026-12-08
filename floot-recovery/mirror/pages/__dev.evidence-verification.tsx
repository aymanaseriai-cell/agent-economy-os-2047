import React, {useState} from "react";
import { Button } from "../components/Button";
import { getRecoveryVerdict, type OutputType } from "../endpoints/__dev/recovery-verdict_GET.schema";

export default function EvidenceVerification() {
  const [loading,setLoading] = useState(false);
  const [error,setError] = useState(false);
  const [verdict,setVerdict] = useState<OutputType|null>(null);
  async function run(fixture: "pass" | "fail") {
    setLoading(true); setError(false); setVerdict(null);
    try { setVerdict(await getRecoveryVerdict(fixture)); }
    catch { setError(true); }
    finally { setLoading(false); }
  }
  return <main style={{maxWidth: 760, margin:"auto", padding:"48px 24px", overflowWrap:"anywhere"}}>
    <title>Buyer Gate | Floot Recovery Preview</title><a href="/dashboard">← Workspace</a>
    <h1>Buyer Gate evidence workspace</h1>
    <p>Server-side check of fixed synthetic GitHub fixtures. No private records, user uploads or release approval.</p>
    <div style={{display:"flex",gap:12,flexWrap:"wrap"}}>
      <Button disabled={loading} onClick={()=>void run("pass")}>Verify complete matrix</Button>
      <Button disabled={loading} variant="outline" onClick={()=>void run("fail")}>Verify skipped repair</Button>
    </div>
    <p role="status">{loading ? "Verifying…" : error ? "Preview check unavailable." : verdict ? (verdict.passed ? "PASS: synthetic fixture" : "FAIL: required predicate not met") : "Choose a bundled fixture."}</p>
    {verdict && <><ul>{verdict.checks.map(c=><li key={c.id}>{c.id}: {c.observed} ({c.passed ? "PASS" : "FAIL"})</li>)}</ul>
      <p>Policy SHA-256: <code>{verdict.policySha256}</code></p><p>Artifact SHA-256: <code>{verdict.artifactSha256}</code></p>
      <a download={`buyer-gate-${verdict.fixture}.json`} href={`/_api/__dev/recovery-receipt?fixture=${verdict.fixture}`}>Download synthetic receipt (JSON)</a></>}
    <p>Checks declarations and digests only, not execution, identity, provenance, freshness or payment.</p>
  </main>;
}
