# Floot evidence dashboard · review overlay only

This overlay does not change the byte-exact provider mirror or install itself. Its intended preview entry point is the existing **development-only** `pages/__dev.evidence-verification.tsx` route. Copy the overlay file to that exact route only in an authorized isolated preview after review. Do not add its endpoint imports or navigation to production pages.

The functional panel runs the two bundled synthetic fixtures and provides the corresponding versioned JSON fixture receipt only after the browser receives the matching fixed response. It starts with no request, suppresses stale results while loading and on error, and explicitly distinguishes synthetic downloads from account-owned receipt history. It does not connect a sign-in flow, write Supabase state, read private history, accept uploads, or change #98.

## Reproduce without editing provider source

In Floot's `run_code_in_browser` module, adapt the overlay's two parent-relative imports to project-root relative paths and remove its `export default EvidenceDashboard;` line. Append the separately stored browser harness after removing the harness imports of React's `createElement`, the candidate route, and the verdict client, plus the redundant `Fixture` type (these already exist in the combined source). Execute against the unpublished Recovery preview. The module mounts the actual candidate in a detached React root, performs real read-only requests for the two hosted fixtures and their two JSON receipts, injects only the error conditions locally, and unmounts in `finally`.

On 8 December 2026, six observations passed: no network on idle and protected-history notice; hosted positive verdict and downloadable receipt; stale receipt hidden and controls disabled while pending; hosted skipped-repair failure and corresponding receipt; mismatched fixture rejected without a receipt; simulated network failure clears the previous result. This is a transient hosted browser harness, not a deployment of the overlay or a standalone authenticated-dashboard acceptance test. No production, schema, source mirror, contact, or release state changed.
