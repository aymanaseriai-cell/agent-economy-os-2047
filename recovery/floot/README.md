# Floot recovery snapshot — 2026-12-04

Reconstructed preview, not an export of the lost original project. The four page and design files below are a line-preserving snapshot of the custom preview files. Start with a fresh Floot React project with its seeded component library; copy `base.css`, `pages/_index.tsx`, `pages/_index.module.css` and `static/__dev/design-principles.md` to the corresponding paths. The page uses the seeded `components/Button` component. This is not a standalone React application or database backup.

Verification: Floot shipping-source typecheck clean; hosted browser rendered the heading and accepted the complete synthetic scenario, rejected the skipped-repair scenario. A named Floot checkpoint was created. Preview only, not production; no payment or private intake routes. No tokens, project secrets, wallet keys, or database contents included.

## Recovery scope

- Preserve main and release gate #98. Existing local Buyer Gate code and GitHub Pages are the durable public entry points; candidate #161 needs review before release.
- Current Supabase account has three existing preview functions and three tables, including a private replay ledger. Keep existing rows; historical database data is not reconstructed by source code. Validate backups, migration compatibility, grants and deployed source before writes.
- Replay hardening #91: exact head `4355b2e417f6aeb86718020d054a3192856564dd` passed 67 deterministic tests, 7 isolated PostgreSQL tests and 3 integration tests; live integration and historical ledger continuity unproven.
- Payment recovery #167: external capability check remains failed (403/404). Keep real settlement disabled until independent testnet evidence and release approval.
- Reconnect the original Cloudflare account, OpenAI API project and marketplaces; verify control and inventory before DNS, billing or payment changes. Lost credentials must be rotated, not stored in GitHub. Lost wallet keys or external data cannot be regenerated from source.
- Do not treat tests, preview traffic, or outreach as sales. No production publish or charge requested by this snapshot.

## Restore the recorded tests (2026-12-05)

Copy `helpers/recoveryDemo.spec.tsx`, `helpers/useDebounce.spec.tsx`, and `helpers/useDebounce.tsx` into the corresponding files in the **unpublished** Floot Recovery preview. The demo spec requires the seeded Floot React component library and Floot test runtime; it is not a standalone Node test. In Floot, run both specs before trusting a restored preview. The source snapshot does not include the original project, historical database, platform version history, secrets, or a production deployment.
