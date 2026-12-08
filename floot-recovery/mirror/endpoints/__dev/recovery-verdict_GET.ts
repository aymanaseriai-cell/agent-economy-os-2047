import { schema, type OutputType } from "./recovery-verdict_GET.schema";
import { recoveryFixture } from "../../helpers/recoveryFixture";
const headers = {"Cache-Control":"no-store"};
export async function handle(request: Request): Promise<Response> {
  const query = new URL(request.url).searchParams;
  const entries = [...query.entries()];
  const fixture = schema.safeParse(entries.length === 1 && entries[0][0] === "fixture" ? entries[0][1] : null);
  if (!fixture.success) return Response.json({error:"INVALID_FIXTURE"}, {status:400, headers});
  try {
    const verdict: OutputType = await recoveryFixture(fixture.data);
    return Response.json(verdict, {headers});
  } catch {
    return Response.json({error:"CHECK_UNAVAILABLE"}, {status:503, headers});
  }
}
