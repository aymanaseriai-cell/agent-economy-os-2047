import { recoverySession } from "../../helpers/recoverySession";
import type { OutputType } from "./recovery-session_GET.schema";
export async function handle(request: Request): Promise<Response> {
  const outcome = await recoverySession(request.headers.get("authorization"), (process.env as typeof process.env & {FLOOT_REBUILD_PUBLISHABLE_KEY?: string}).FLOOT_REBUILD_PUBLISHABLE_KEY);
  const body: OutputType = outcome === "authenticated" ? {authenticated:true} :
    {error:outcome === "denied" ? "NO_SESSION" : "AUTH_UNAVAILABLE"};
  return Response.json(body, {status:outcome === "authenticated" ? 200 : outcome === "denied" ? 401 : 503,
    headers:{"Cache-Control":"no-store","Vary":"Authorization"}});
}
