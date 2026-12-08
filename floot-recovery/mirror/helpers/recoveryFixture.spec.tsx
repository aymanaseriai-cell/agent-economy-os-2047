import { recoveryFixture } from "./recoveryFixture";
import { handle } from "../endpoints/__dev/recovery-verdict_GET";
describe("Recovery matrix fixtures", () => {
  it("passes the pinned GitHub complete matrix without claiming real evidence", async () => {
    const r = await recoveryFixture("pass");
    expect(r.passed).toBeTrue();
    expect(r.policySha256).toBe("ae7d7d0a4f151cd4e6751b035e945ea0559917aa5afa08413dad1fc3bc992b38");
    expect(r.artifactSha256).toMatch(/^[0-9a-f]{64}$/);
    expect(r.checks.map(x=>x.id)).toEqual(["edit","reconstruct","repair"]);
    expect(r.executionVerified || r.provenanceVerified || r.buyerIdentityVerified || r.paymentVerified || r.freshnessVerified).toBeFalse();
  });
  it("fails the skipped repair and produces a different artifact digest", async () => {
    const r = await recoveryFixture("fail");
    expect(r.passed).toBeFalse();
    expect(r.checks.filter(x=>!x.passed)).toEqual([{id:"repair",observed:"skipped",passed:false}]);
    expect(r.artifactSha256).not.toBe((await recoveryFixture("pass")).artifactSha256);
  });
  it("serves the fixture without caching", async () => {
    const res = await handle(new Request("https://example.test/?fixture=pass"));
    expect(res.status).toBe(200);
    expect(res.headers.get("cache-control")).toBe("no-store");
    expect((await res.json()).passed).toBeTrue();
  });
  it("rejects missing, duplicate, and unsupported fixture selections", async () => {
    for (const query of ["","?fixture=pass&fixture=fail","?fixture=unknown","?fixture=pass&extra=1"]) {
      const res = await handle(new Request("https://example.test/" + query));
      expect(res.status).toBe(400);
      expect(await res.json()).toEqual({error:"INVALID_FIXTURE"});
    }
  });
});
