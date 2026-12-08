import { z } from "zod";
import type { recoveryFixture } from "../../helpers/recoveryFixture";
export const schema = z.enum(["pass", "fail"]);
export type OutputType = Awaited<ReturnType<typeof recoveryFixture>>;
export async function getRecoveryVerdict(fixture: z.infer<typeof schema>): Promise<OutputType> {
  const res = await fetch("/_api/__dev/recovery-verdict?fixture=" + schema.parse(fixture), {cache:"no-store", credentials:"same-origin"});
  if (!res.ok) throw new Error("Preview check unavailable");
  return res.json();
}
