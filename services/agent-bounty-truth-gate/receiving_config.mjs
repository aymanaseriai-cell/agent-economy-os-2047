const ADDRESS = /^0x[0-9a-fA-F]{40}$/;
const REF = /^[a-z]{20}$/;
export function assessReceivingConfig(row, approvedPayee, projectRef, approvedProjectRef) {
  const validAddress = v => typeof v === "string" && ADDRESS.test(v) && !/^0x0{40}$/i.test(v);
  const fail = reason => ({ready:false, payment_release_authorized:false, reason});
  if (typeof projectRef !== "string" || !REF.test(projectRef) || projectRef !== approvedProjectRef) return fail("unverified_project");
  if (!validAddress(approvedPayee)) return fail("unverified_payee");
  if (!row || row.id !== "primary" || row.enabled !== true) return fail("disabled_or_missing_config");
  if (row.chain_id !== 8453 || row.asset !== "USDC") return fail("wrong_asset_or_network");
  if (!validAddress(row.address) || row.address.toLowerCase() !== approvedPayee.toLowerCase()) return fail("payee_mismatch");
  return {ready:true,payment_release_authorized:false,reason:"configuration_match_only"};
}
