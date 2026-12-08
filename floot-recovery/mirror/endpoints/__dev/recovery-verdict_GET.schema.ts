import type { recoveryFixture } from "../../helpers/recoveryFixture";
export function parseFixture(value: unknown): "pass" | "fail" | null {
  return value === "pass" || value === "fail" ? value : null;
}
export function recoveryFixtureQuery(url: string) {
  const entries = Array.from(new URL(url).searchParams.entries());
  return entries.length === 1 && entries[0][0] === "fixture" ? parseFixture(entries[0][1]) : null;
}
export type OutputType = Awaited<ReturnType<typeof recoveryFixture>>;
export async function getRecoveryVerdict(fixture: "pass" | "fail"): Promise<OutputType> {
  const selected = parseFixture(fixture);
  if (!selected) throw new Error("Invalid fixture");
  const res = await fetch("/_api/__dev/recovery-verdict?fixture=" + selected, {cache:"no-store", credentials:"same-origin"});
  if (!res.ok) throw new Error("Preview check unavailable");
  return res.json();
}
