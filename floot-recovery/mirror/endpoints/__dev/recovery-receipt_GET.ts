import { recoveryFixtureQuery } from "./recovery-verdict_GET.schema";
import type { OutputType } from "./recovery-receipt_GET.schema";
import { recoveryFixture } from "../../helpers/recoveryFixture";
const headers = {"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"};
export async function handle(request: Request) {
  const fixture = recoveryFixtureQuery(request.url);
  if (!fixture) return Response.json({error:"INVALID_FIXTURE"}, {status:400,headers});
  try {
    const result = await recoveryFixture(fixture);
    const receipt: OutputType = {schema:"agent-economy.recovery-receipt/1",sourceCommit:"356d26d03b07c1c8c58eab92e0322624a248d823",result};
    return Response.json(receipt, {headers:{...headers,"Content-Disposition":'attachment; filename="buyer-gate-' + fixture + '.json"'}});
  } catch {
    return Response.json({error:"RECEIPT_UNAVAILABLE"}, {status:503,headers});
  }
}
