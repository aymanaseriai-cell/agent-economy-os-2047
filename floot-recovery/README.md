# Floot Recovery — dev-only Buyer Gate and session boundary

Source baseline: `356d26d03b07c1c8c58eab92e0322624a248d823`. These files are an additive mirror of the specified Floot Recovery preview, not an export of the original Floot deployment or a release. Do not publish, merge, or attach a production service under this change. Release gate: [#98](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/98).

## Verification
- Buyer Gate example comes from the baseline's three `examples/matrix-demo` JSON files. The documented policy pin is checked before evaluation. This is a bounded port for the two fixed fixture selections only, not the generic Python engine.
- In Floot, open `/__dev/evidence-verification` in the unpublished editor preview. The first button returns PASS; the second returns FAIL and identifies the skipped repair. The backing GET returns 200 for each verdict, 400 for invalid selection. Browser smoke verified both buttons against the actual preview API.
- Run targeted Floot typecheck and all six existing/new specs in Recovery. No uploaded records, telemetry, durable writes, third-party files, or financial operations.
- Session check is dev-only at `/_api/__dev/recovery-session`. It accepts only a bearer session with a server-side binding to the existing Rebuild project's official Auth endpoint. It forwards neither cookies nor redirects, never returns identity or credentials, and grants no database role. A publishable key provided by the owner in Floot resource `FLOOT_REBUILD_PUBLISHABLE_KEY` is required. Do not use a secret/service-role key. Actual Floot VM to Supabase Auth transport returned 401 without a session. The preview's own missing-session case returned 401. A positive hosted authenticated session and evidence storage/authorization integration are not verified; local simulated outcomes do not establish either.

## Recovery / rollback
- Provider baseline: Floot checkpoint `09ac809b-5142-4fc1-8f63-e4a70e1931bc` (read-only workspace).
- Provider candidate: Floot checkpoint `38d16269-f342-407e-b9dd-ba34adcf83ad`.
- Reapply `floot-recovery/mirror/` paths only in non-production Recovery; do not overwrite unrelated editor changes. Roll back with the baseline checkpoint only after checking for concurrent edits; no production rollout or rollback was executed.
