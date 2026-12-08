// Synthetic review-only comparison; no connections, external effects, or production approval.
// Source for the comparison pattern, independently implemented: https://github.com/github/scientist
function compareCutover(expectedIds, oldRun, replacementRun) {
  if (!Array.isArray(expectedIds) || !expectedIds.length || expectedIds.some(id => typeof id !== "string" || id.trim() === "") || new Set(expectedIds).size !== expectedIds.length) {
    return { verdict: "INCONCLUSIVE", reason: "invalid-expected-sample" };
  }
  function observe(run) {
    if (!run || run.captureComplete !== true || !Array.isArray(run.events)) return null;
    const seen = new Map(expectedIds.map(id => [id, 0]));
    for (const event of run.events) {
      if (!event || typeof event.orderId !== "string" || typeof event.effect !== "string" || !["captured-confirmation", "suppressed"].includes(event.effect) || !seen.has(event.orderId)) return null;
      if (event.effect === "captured-confirmation") seen.set(event.orderId, seen.get(event.orderId) + 1);
    }
    return seen;
  }
  if (oldRun?.environment !== "offline-sink" || replacementRun?.environment !== "offline-sink") return { verdict: "INCONCLUSIVE", reason: "offline-sink-required" };
  const baseline = observe(oldRun), candidate = observe(replacementRun);
  if (!baseline || !candidate) return { verdict: "INCONCLUSIVE", reason: "capture-incomplete-or-invalid" };
  const rows = expectedIds.map(orderId => ({ orderId, expected: 1, baseline: baseline.get(orderId), replacement: candidate.get(orderId) }));
  return { verdict: rows.some(row => row.baseline !== 1 || row.replacement !== 1) ? "HOLD" : "PASS_THIS_CHECK_ONLY", rows };
}

function selfTest() {
  const ok = {environment:"offline-sink",captureComplete:true,events:[{orderId:"DEMO-318",effect:"captured-confirmation"},{orderId:"DEMO-319",effect:"captured-confirmation"}]};
  const poor={...ok,events:[ok.events[0],ok.events[0]]};
  const ids=["DEMO-318","DEMO-319"];
  const cases=[
    [ids,ok,ok,"PASS_THIS_CHECK_ONLY"],
    [ids,ok,poor,"HOLD"],
    [ids,poor,ok,"HOLD"],
    [ids,ok,{...ok,captureComplete:false},"INCONCLUSIVE"],
    [ids,ok,{...ok,events:[...ok.events,{orderId:"OTHER",effect:"captured-confirmation"}]},"INCONCLUSIVE"],
    [ids,ok,{...ok,environment:"production"},"INCONCLUSIVE"],
    [[],ok,ok,"INCONCLUSIVE"]
  ];
  for (const [e,a,b,want] of cases) if(compareCutover(e,a,b).verdict!==want) throw new Error(`Expected ${want}`);
  const found=compareCutover(ids,ok,poor);
  if(found.rows[0].replacement!==2||found.rows[1].replacement!==0) throw new Error("Missing exact discrepancy");
  return cases.length;
}

console.log(`Passed ${selfTest()} synthetic cases`);
