import { handle } from "../endpoints/__dev/recovery-receipt_GET";
describe("Downloadable fixed evidence receipts", () => {
  it("returns deterministic downloads with the correct verdict", async () => {
    const generated: string[] = [];
    for (const fixture of ["pass","fail"]) {
      const url = new Request("https://example.test/?fixture=" + fixture);
      const response = await handle(url);
      expect(response.status).toBe(200);
      expect(response.headers.get("Content-Disposition")).toBe('attachment; filename="buyer-gate-' + fixture + '.json"');
      expect(response.headers.get("Cache-Control")).toBe("no-store");
      const serialized = await response.text();
      expect(serialized).toEqual(await (await handle(url)).text());
      const receipt = JSON.parse(serialized);
      expect(receipt.schema).toBe("agent-economy.recovery-receipt/1");
      expect(receipt.result.passed).toBe(fixture === "pass");
      expect(receipt.result.executionVerified).toBeFalse();
      generated.push(receipt.result.artifactSha256);
    }
    expect(generated[0]).not.toEqual(generated[1]);
  });
  it("rejects unsupported or duplicate fixture selection", async () => {
    for (const query of ["","?fixture=live","?fixture=pass&fixture=pass"]) {
      const res = await handle(new Request("https://example.test/" + query));
      expect(res.status).toBe(400);
      expect(res.headers.get("Content-Disposition")).toBeNull();
    }
  });
});
