import { recoveryReceipts } from "./recoveryReceipts";
import { handle } from "../endpoints/__dev/recovery-receipts_GET";
describe("Recovery receipt read boundary", () => {
  const token = "Bearer aaa.bbb.ccc";
  const key = "sb_publishable_TEST";
  const uid = "123e4567-e89b-12d3-a456-426614174000";
  const user = {id:uid,role:"authenticated",is_anonymous:false};
  const row = {receipt_id:uid,created_at:"2026-12-08T18:00:00+00:00",fixture:"pass",verdict:true,
    policy_sha256:"a".repeat(64),artifact_sha256:"b".repeat(64),owner_id:uid};
  it("denies signed-out requests before any provider call", async () => {
    const send = jasmine.createSpy("fetch");
    expect(await recoveryReceipts(null,key,send)).toEqual({kind:"denied"});
    expect(send).not.toHaveBeenCalled();
    const result = await handle(new Request("https://example.test/"));
    expect(result.status).toBe(401);
    expect(result.headers.get("Cache-Control")).toBe("no-store");
  });
  it("uses only a pinned bounded GET and never returns owner data", async () => {
    const send = jasmine.createSpy("fetch").and.returnValues(Promise.resolve(Response.json(user)),Promise.resolve(Response.json([row])));
    expect(await recoveryReceipts(token,key,send)).toEqual({kind:"ok",items:[{
      receiptId:uid,createdAt:row.created_at,fixture:"pass",verdict:true,policySha256:row.policy_sha256,artifactSha256:row.artifact_sha256
    }]});
    const [url,init] = send.calls.argsFor(1);
    expect(url).toContain(".supabase.co/rest/v1/recovery_evidence_receipts?select=");
    expect(url).toContain("limit=20");
    expect(url).not.toContain("owner_id");
    expect(init.headers.Authorization).toBe(token);
    expect(init.method).toBe("GET");
    expect(init.redirect).toBe("error");
  });
  it("returns a valid empty collection but no fake data when the backend is absent", async () => {
    let send = jasmine.createSpy("fetch").and.returnValues(Promise.resolve(Response.json(user)),Promise.resolve(Response.json([])));
    expect(await recoveryReceipts(token,key,send)).toEqual({kind:"ok",items:[]});
    send = jasmine.createSpy("fetch").and.returnValues(Promise.resolve(Response.json(user)),Promise.resolve(new Response(null,{status:404})));
    expect(await recoveryReceipts(token,key,send)).toEqual({kind:"unavailable"});
  });
  it("fails closed on malformed records, provider denial and oversized response count", async () => {
    for (const response of [Response.json([{...row,verdict:false}]),Response.json(Array(21).fill(row)),new Response(null,{status:403})]){
      const send = jasmine.createSpy("fetch").and.returnValues(Promise.resolve(Response.json(user)),Promise.resolve(response));
      expect(await recoveryReceipts(token,key,send)).toEqual({kind:response.status===403?"denied":"unavailable"});
    }
  });
  it("does not accept caller-specified filters", async () => {
    const result = await handle(new Request("https://example.test/?limit=900"));
    expect(result.status).toBe(400);
  });
});
