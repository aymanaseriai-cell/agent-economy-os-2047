# Supabase recovery snapshot — 2026-12-04

Recovered source from the three currently accessible **preview** deployments. This is a review-only archive, not a deployable production release, not a backup of the lost original account, and not a database dump.

| Function | Observed version | Gateway verify_jwt | Source handling |
|---|---:|---|---|
| enterprise-inquiry-preview | 5 | false | Source retained; requires a modern server secret at runtime. Private intake remains paused. |
| bountytruth-preview | 1 | true | Receiving address removed from the archived source (recipient: null). No paid route. |
| work-covenant-rebuild-preview | 2 | true | Both project-specific URL references replaced by REPLACE_WITH_PROJECT_REF. Requires independently configured Auth and app_metadata.ae_rebuild_preview grant. Replay protection remains disabled in this preview. |

The provider-reported deployed bundle digests were 1672fae51f832696ff7f4fe999f3937ad60b7b5cfb3d1781138ddd28295df3f8, a13f0ace55b53b3f4fb58ac5bf8a31d5218845734fd1ffbe6212cb5c5d46d4e3, and e77154a19120241cedaf20d0efd9f752b228afbb7f2462ee50fed3a79181f73e, respectively. The digests describe the observed deployed bundles, NOT the redacted files in this archive.

## Recovery order
1. Preserve the current database and function deployments. Inventory private backups and obtain the original account's exports if available.
2. Verify the five observed migrations: primary_receiving_wallet_registry, create_private_enterprise_inquiries, prevent_duplicate_enterprise_inquiries, enterprise_inquiry_email_rate_guard, stage_private_replay_ledger. Do not replay migrations against an existing database without reviewing state.
3. Preserve RLS and least privilege on payment_receiving_config, enterprise_inquiries and ae_replay_private.claims. Source cannot recover lost rows or demonstrate historical replay continuity.
4. In an isolated environment, replace the Work Covenant project placeholder with the independently verified target project reference. Keep authentication mandatory and no replay/payment claims. Never copy runtime API keys into source control. The enterprise function expects SUPABASE_SECRET_KEYS and SUPABASE_URL; Work Covenant expects SUPABASE_PUBLISHABLE_KEYS. Use runtime secret configuration only.
5. Review the archived sources, regression-test and compare against the current approved candidates, notably #91. The archive is not a release authorization. Preserve #98 and the payment hold. No deployment, migration execution, key rotation, private intake reopening, payment or live transaction was performed by this snapshot.

No database contents, wallet private keys, API key values or credentials are included. The two noted source redactions are intentional; do not claim exact deployed byte parity for those files.
