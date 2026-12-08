import type { recoveryReceipts } from "../../helpers/recoveryReceipts";
export type OutputType = Pick<Extract<Awaited<ReturnType<typeof recoveryReceipts>>, {kind:"ok"}>,"items">
  | {error:"NO_SESSION"|"RECEIPTS_UNAVAILABLE"|"INVALID_QUERY"};
