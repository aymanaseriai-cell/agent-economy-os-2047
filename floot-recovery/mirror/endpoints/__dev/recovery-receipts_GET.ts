import { recoveryReceipts } from "../../helpers/recoveryReceipts";
import type { OutputType } from "./recovery-receipts_GET.schema";
const headers = {"Cache-Control":"no-store","Vary":"Authorization","X-Content-Type-Options":"nosniff"};
export async function handle(request: Request) {
  if (new URL(request.url).search) return Response.json({error:"INVALID_QUERY"} satisfies OutputType,{status:400,headers});
  const result = await recoveryReceipts(request.headers.get("authorization"),
    (process.env as typeof process.env & {FLOOT_REBUILD_PUBLISHABLE_KEY?: string}).FLOOT_REBUILD_PUBLISHABLE_KEY);
  if (result.kind==="ok") return Response.json({items:result.items} satisfies OutputType,{headers});
  const error = result.kind==="denied" ? "NO_SESSION" : "RECEIPTS_UNAVAILABLE";
  return Response.json({error} satisfies OutputType,{status:result.kind==="denied" ? 401 : 503,headers});
}
