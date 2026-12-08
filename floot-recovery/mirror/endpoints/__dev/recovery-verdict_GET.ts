import { recoveryFixtureQuery, type OutputType } from "./recovery-verdict_GET.schema";
import { recoveryFixture } from "../../helpers/recoveryFixture";
const headers = {"Cache-Control":"no-store"};
export async function handle(request: Request): Promise<Response> {
  const fixture = recoveryFixtureQuery(request.url);
  if (fixture === null) return Response.json({error:"INVALID_FIXTURE"}, {status:400, headers});
  try {
    const verdict: OutputType = await recoveryFixture(fixture);
    return Response.json(verdict, {headers});
  } catch {
    return Response.json({error:"CHECK_UNAVAILABLE"}, {status:503, headers});
  }
}
