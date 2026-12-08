import { recoverySession } from "./recoverySession";
import { handle } from "../endpoints/__dev/recovery-session_GET";
describe("Recovery session boundary", () => {
  const fakeToken = "Bearer aaa.bbb.ccc";
  const key = "sb_publishable_TEST";
  const user = {id:"123e4567-e89b-12d3-a456-426614174000",role:"authenticated",is_anonymous:false};
  it("denies missing credentials without a provider call", async () => {
    const fetcher = jasmine.createSpy("fetch");
    expect(await recoverySession(null,key,fetcher)).toBe("denied");
    expect(fetcher).not.toHaveBeenCalled();
    expect((await handle(new Request("https://example.test/"))).status).toBe(401);
  });
  it("rejects unavailable or privileged key configuration", async () => {
    const fetcher = jasmine.createSpy("fetch");
    for (const value of [undefined, "sb_secret_TEST"]) expect(await recoverySession(fakeToken,value,fetcher)).toBe("unavailable");
    expect(fetcher).not.toHaveBeenCalled();
  });
  it("accepts only an authenticated nonanonymous user confirmed by pinned Auth", async () => {
    const fetcher = jasmine.createSpy("fetch").and.callFake(async () => Response.json(user));
    expect(await recoverySession(fakeToken,key,fetcher)).toBe("authenticated");
    expect(fetcher).toHaveBeenCalledTimes(1);
    expect(fetcher.calls.argsFor(0)[0]).toBe("https://mtsegeqjmjsqseoochtq.supabase.co/auth/v1/user");
    expect(fetcher.calls.argsFor(0)[1].redirect).toBe("error");
  });
  it("denies anonymous sessions and fails closed on provider outages", async () => {
    expect(await recoverySession(fakeToken,key,async()=>Response.json({...user,is_anonymous:true}))).toBe("denied");
    expect(await recoverySession(fakeToken,key,async()=>new Response(null,{status:401}))).toBe("denied");
    expect(await recoverySession(fakeToken,key,async()=>new Response(null,{status:503}))).toBe("unavailable");
    expect(await recoverySession(fakeToken,key,async()=>{throw new Error("network");})).toBe("unavailable");
  });
});
