import { recoverySession } from "./recoverySession";

const listUrl = "https://mtsegeqjmjsqseoochtq.supabase.co/rest/v1/recovery_evidence_receipts?select=receipt_id,created_at,fixture,verdict,policy_sha256,artifact_sha256&order=created_at.desc,receipt_id.desc&limit=20";
const sha = /^[0-9a-f]{64}$/;
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const timestamp = /^\d{4}-\d{2}-\d{2}T[0-9:.]+(?:Z|[+-][0-9:]+)$/;
type Receipt = {receiptId: string; createdAt: string; fixture: "pass" | "fail"; verdict: boolean; policySha256: string; artifactSha256: string};
type Outcome = {kind:"ok"; items: Receipt[]} | {kind:"denied"|"unavailable"};
function parse(v: unknown): Receipt {
  if (!v || typeof v !== "object") throw new Error("Unexpected receipt");
  const row = v as Record<string,unknown>;
  const {receipt_id,created_at,fixture,verdict,policy_sha256,artifact_sha256} = row;
  if (typeof receipt_id!=="string" || !uuid.test(receipt_id) ||
      typeof created_at!=="string" || !timestamp.test(created_at) || !Number.isFinite(Date.parse(created_at)) ||
      !(fixture==="pass" || fixture==="fail") || verdict!==(fixture==="pass") ||
      typeof policy_sha256!=="string" || !sha.test(policy_sha256) ||
      typeof artifact_sha256!=="string" || !sha.test(artifact_sha256)) throw new Error("Unexpected receipt");
  return {receiptId:receipt_id,createdAt:created_at,fixture,verdict,policySha256:policy_sha256,artifactSha256:artifact_sha256};
}
export async function recoveryReceipts(
  authorization: string|null,
  key: string|undefined,
  send: typeof fetch = globalThis.fetch
): Promise<Outcome> {
  const outcome = await recoverySession(authorization,key,send);
  if(outcome!=="authenticated") return {kind:outcome};
  // Same verified caller token, never a service/admin token. Only the database decides ownership.
  if(!authorization || !key) return {kind:"unavailable"};
  try {
    const response = await send(listUrl,{
      method:"GET", cache:"no-store", redirect:"error", signal:AbortSignal.timeout(5000),
      headers:{apikey:key,Authorization:authorization,Accept:"application/json"}
    });
    if(response.status===401 || response.status===403) return {kind:"denied"};
    if(!response.ok) return {kind:"unavailable"};
    const rows: unknown = await response.json();
    if(!Array.isArray(rows) || rows.length>20) return {kind:"unavailable"};
    return {kind:"ok",items:rows.map(parse)};
  } catch {
    return {kind:"unavailable"};
  }
}
