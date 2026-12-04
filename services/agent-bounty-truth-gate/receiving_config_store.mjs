// Server-only configuration preflight. No signing, settlement, or payment release.
import {assessReceivingConfig} from "./receiving_config.mjs";
const fail = reason => ({ready:false,payment_release_authorized:false,reason});
const REF = /^[a-z]{20}$/;
const ADDRESS = /^0x[0-9a-fA-F]{40}$/;
const MAX_BYTES = 4096;

async function boundedJson(response) {
  if (!response.body) throw Error("missing_body");
  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8", {fatal:true});
  let size = 0, text = "";
  try {
    for (;;) {
      const {done,value} = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > MAX_BYTES) { await reader.cancel(); throw Error("oversized"); }
      text += decoder.decode(value, {stream:true});
    }
    return JSON.parse(text + decoder.decode());
  } finally { reader.releaseLock(); }
}

export async function checkReceivingConfigStore({projectRef,approvedProjectRef,approvedPayee,serverSecret,fetcher=globalThis.fetch} = {}) {
  if (typeof projectRef !== "string" || !REF.test(projectRef) || projectRef !== approvedProjectRef)
    return fail("unverified_project");
  if (typeof approvedPayee !== "string" || !ADDRESS.test(approvedPayee) || /^0x0{40}$/i.test(approvedPayee))
    return fail("unverified_payee");
  // Only modern server secret keys; never accept browser publishable keys or caller authorization.
  if (typeof serverSecret !== "string" || !/^sb_secret_[A-Za-z0-9_-]{10,512}$/.test(serverSecret))
    return fail("missing_server_secret");
  const url = new URL("https://" + projectRef + ".supabase.co/rest/v1/payment_receiving_config");
  url.searchParams.set("select","id,chain_id,asset,address,enabled");
  url.searchParams.set("id","eq.primary");
  url.searchParams.set("limit","2");
  try {
    const response = await fetcher(url.toString(), {method:"GET",headers:{apikey:serverSecret,accept:"application/json"},redirect:"error",cache:"no-store",signal:AbortSignal.timeout(5000)});
    if (!response.ok) return fail("configuration_store_unavailable");
    const data = await boundedJson(response);
    if (!Array.isArray(data) || data.length !== 1) return fail("configuration_row_not_unique");
    return assessReceivingConfig(data[0],approvedPayee,projectRef,approvedProjectRef);
  } catch {
    return fail("configuration_store_unavailable");
  }
}
