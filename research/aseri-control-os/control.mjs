// Read-only shared control report. No network or side effects.
export function buildControlReport(input) {
  const fail = (m) => { throw new TypeError(m); };
  const obj = (x) => x !== null && typeof x === "object" && !Array.isArray(x);
  const fields = (x, keys, name) => {
    if (!obj(x) || Object.keys(x).length !== keys.length || keys.some(k => !Object.prototype.hasOwnProperty.call(x,k))) fail("Invalid fields: " + name);
  };
  const count = (x, name) => { if (x !== null && (!Number.isSafeInteger(x) || x < 0)) fail("Invalid count: " + name); };
  const iso = (x) => typeof x === "string" && /^\d{4}-\d{2}-\d{2}$/.test(x) && Number.isFinite(Date.parse(x)) && new Date(x).toISOString().slice(0,10) === x;
  fields(input, ["schema","dataMode","asOf","projects"], "snapshot");
  if (input.schema !== "aseri-control-input/1" || !["synthetic","operator_reported"].includes(input.dataMode) || !iso(input.asOf)) fail("Invalid snapshot metadata");
  fields(input.projects, ["agent-economy-os","aseri-systems"], "projects");
  const results = {};
  for (const id of ["agent-economy-os","aseri-systems"]) {
    const p = input.projects[id];
    fields(p, ["indexedPages","discoveredNotIndexedPages","savedKeywordCandidates","search","commerce","releaseGate"], id);
    for (const k of ["indexedPages","discoveredNotIndexedPages","savedKeywordCandidates"]) count(p[k], k);
    fields(p.search, ["start","end","impressions","clicks","queryTop10Count"], "search");
    const s = p.search;
    if (!iso(s.start) || !iso(s.end) || s.start > s.end || s.end > input.asOf) fail("Invalid measurement window");
    for (const k of ["impressions","clicks","queryTop10Count"]) count(s[k],k);
    if (s.impressions !== null && s.clicks !== null && s.clicks > s.impressions) fail("Clicks exceed impressions");
    // A counted query needs at least one impression in the same property and window.
    if (s.impressions !== null && s.queryTop10Count !== null && s.queryTop10Count > s.impressions) {
      fail("Top-10 queries exceed impressions");
    }
    fields(p.commerce, ["verifiedPaidOrders","receivedRevenueCents"], "commerce");
    for (const k of ["verifiedPaidOrders","receivedRevenueCents"]) count(p.commerce[k],k);
    if (!["open","closed","unknown","not_applicable"].includes(p.releaseGate) || (id==="agent-economy-os" && p.releaseGate==="not_applicable")) fail("Invalid release gate");
    let nextReview;
    if (p.indexedPages === null || p.discoveredNotIndexedPages === null) nextReview = "establish_index_baseline";
    else if (p.discoveredNotIndexedPages > 0 || p.indexedPages === 0) nextReview = "review_index_eligibility_and_existing_cadence";
    else if (s.queryTop10Count === null) nextReview = "await_query_level_evidence";
    else if (s.clicks === null) nextReview = "establish_click_baseline";
    else if (s.clicks === 0) nextReview = "review_relevant_query_fit";
    else if (p.commerce.verifiedPaidOrders === null) nextReview = "reconcile_order_evidence";
    else if (p.commerce.verifiedPaidOrders === 0) nextReview = "review_conversion_path";
    else nextReview = "review_repeatable_revenue";
    results[id] = { indexedPages:p.indexedPages, discoveredNotIndexedPages:p.discoveredNotIndexedPages, savedKeywordCandidates:p.savedKeywordCandidates, search:{...s}, commerce:{...p.commerce}, releaseGate:p.releaseGate, nextReview, rankingClaim: s.queryTop10Count === null ? "unknown" : "operator_reported_only" };
  }
  return {schema:"aseri-control-report/1",dataMode:input.dataMode,asOf:input.asOf,projects:results,authorization:{externalActions:false,spend:false,productionChanges:false,payments:false},limitations:"Operator-provided counts are not independently verified. Null means unknown. Synthetic inputs are not business results. Recommendations are reviews only."};
}
