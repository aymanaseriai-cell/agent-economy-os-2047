// Fixed, GitHub-sourced fixtures only; not a general Buyer Gate port.
// Source: 356d26d03b07c1c8c58eab92e0322624a248d823, examples/matrix-demo.
const policy = "{\n  \"schema\": \"agent-economy.buyer-gate/1\",\n  \"requirements\": [\n    {\n      \"id\": \"edit\",\n      \"type\": \"json_pointer_equals\",\n      \"path\": \"matrix.json\",\n      \"pointer\": \"/cases/edit\",\n      \"expected\": \"passed\"\n    },\n    {\n      \"id\": \"reconstruct\",\n      \"type\": \"json_pointer_equals\",\n      \"path\": \"matrix.json\",\n      \"pointer\": \"/cases/reconstruct\",\n      \"expected\": \"passed\"\n    },\n    {\n      \"id\": \"repair\",\n      \"type\": \"json_pointer_equals\",\n      \"path\": \"matrix.json\",\n      \"pointer\": \"/cases/repair\",\n      \"expected\": \"passed\"\n    }\n  ]\n}\n";
const fixtures = {
  pass: "{\n  \"cases\": {\n    \"edit\": \"passed\",\n    \"reconstruct\": \"passed\",\n    \"repair\": \"passed\"\n  }\n}\n",
  fail: "{\n  \"cases\": {\n    \"edit\": \"passed\",\n    \"reconstruct\": \"passed\",\n    \"repair\": \"skipped\"\n  }\n}\n",
};
const pin = "ae7d7d0a4f151cd4e6751b035e945ea0559917aa5afa08413dad1fc3bc992b38";
async function digest(text: string): Promise<string> {
  const bytes = await globalThis.crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return Array.from(new Uint8Array(bytes), byte => byte.toString(16).padStart(2,"0")).join("");
}
export async function recoveryFixture(fixture: "pass" | "fail") {
  if (fixture !== "pass" && fixture !== "fail") throw new Error("Unknown fixture");
  if (await digest(policy) !== pin) throw new Error("Bundled policy digest mismatch");
  const {requirements} = JSON.parse(policy) as {requirements: {id: "edit"|"reconstruct"|"repair"; pointer: string; expected: string}[]};
  const bytes = fixtures[fixture];
  const {cases} = JSON.parse(bytes) as {cases: Record<"edit"|"reconstruct"|"repair", string>};
  const checks = requirements.map(({id, pointer, expected}) => {
    if (pointer !== "/cases/" + id || !Object.hasOwn(cases, id)) throw new Error("Unknown bundled predicate");
    const observed = cases[id];
    return {id, observed, passed: observed === expected};
  });
  return {
    scope: "bundled-synthetic-only" as const, fixture,
    passed: checks.length === 3 && checks.every(x => x.passed),
    policySha256: pin, artifactSha256: await digest(bytes), checks,
    executionVerified: false as const, provenanceVerified: false as const,
    buyerIdentityVerified: false as const, freshnessVerified: false as const, paymentVerified: false as const
  };
}
