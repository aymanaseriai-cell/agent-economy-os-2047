// Scoped to the existing Rebuild project. No database access and no privilege fallback.
const userEndpoint = "https://mtsegeqjmjsqseoochtq.supabase.co/auth/v1/user";
const jwtPattern = /^Bearer ([A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)$/i;
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export async function recoverySession(
  authorization: string | null,
  publishableKey: string | undefined,
  send: typeof fetch = globalThis.fetch
): Promise<"authenticated" | "denied" | "unavailable"> {
  const match = authorization && authorization.length <= 8192 ? jwtPattern.exec(authorization) : null;
  if (!match) return "denied";
  if (!publishableKey || !/^sb_publishable_[A-Za-z0-9_-]+$/.test(publishableKey)) return "unavailable";
  try {
    const res = await send(userEndpoint, {
      method: "GET", redirect: "error", cache: "no-store",
      headers: { apikey: publishableKey, Authorization: "Bearer " + match[1] },
      signal: AbortSignal.timeout(5000)
    });
    if ([401,403].includes(res.status)) return "denied";
    if (res.status !== 200) return "unavailable";
    const user: unknown = await res.json();
    if (!user || typeof user !== "object" || !("id" in user) || typeof user.id !== "string" || !uuid.test(user.id)) return "unavailable";
    if (!("role" in user) || user.role !== "authenticated" || !("is_anonymous" in user) || user.is_anonymous !== false) return "denied";
    return "authenticated";
  } catch {
    return "unavailable";
  }
}
