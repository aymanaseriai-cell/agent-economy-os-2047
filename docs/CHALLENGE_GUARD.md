# Challenge-bound work evidence (experimental SDK)

**Status: development candidate; not deployed.** This adds a narrow defense against accepting identical technical proof references repeatedly. It does NOT prove buyer identity, agent execution, customer acceptance, or settlement.

## Security boundary

The existing Work Covenant `evaluateContract` re-checks submitted artifact bytes. `challenge_guard.mjs` adds a short-lived, externally pinned context (audience, task, contract, nonce), verifies an Ed25519 signature from an independently pinned public key, re-runs evaluation, rejects self-reported test counts as sufficient proof, and reserves a replay key. A re-signed envelope with a new nonce has the same replay key if task, audience, contract and proof are unchanged.

Threats addressed: task substitution, forged signatures, tampered evidence bytes, expired challenges and duplicate acceptance **only when the storage adapter enforces atomic uniqueness**. Not addressed: malicious trusted signer, stolen keys, compromised evaluator, off-platform reuse, independent execution, legal acceptance or financial settlement.

## Integration

Import `verifyChallengeBoundWork` from `services/agent-work-covenant-2047/challenge_guard.mjs`. Supply `{contract, contract_id, submission, envelope, signature_b64url, trusted_public_key_b64url, expected_audience, expected_task_id, expected_nonce, reserveReplayKey}`.

The trusted Ed25519 raw public key (32 bytes, base64url), audience, task ID and cryptographically random nonce must originate from an independently trusted registration. **Never** trust these values only because a submitter included them in an envelope. The signing message is the UTF-8 string `AgentEconomy2047:challenge-bound-evidence:v1\n` followed by the canonical JSON of the eight normalized envelope fields. Signature is raw Ed25519, 64 bytes, base64url.

The `reserveReplayKey(key,expiresAt)` function **MUST** enforce a globally shared durable atomic unique-key insert, returning true for the first claim only, false for a duplicate, and throwing on outages. A private Postgres table with a primary key and parameterized `INSERT ... ON CONFLICT DO NOTHING RETURNING key` is one design. Never grant direct public write access. Retain claims for at least as long as proof references remain admissible; deleting them after short expiration permits delayed reuse. The in-memory Set used in tests is **not** production storage.

Checks use server-trusted time (`Date.now()` by default); the optional `now_ms` override exists for tests. Envelope lifetime is at most 10 minutes and uses strict `YYYY-MM-DDTHH:MM:SSZ` timestamps. No replay ledger, database migration, endpoint, deploy or payment integration is shipped.

## Tests

```bash
node --test tests/work_covenant/test_core.mjs tests/work_covenant/test_http.mjs tests/work_covenant/test_challenge_guard.mjs
```

Tests cover valid and invalid signatures, tampering, wrong pinned context, expiration, self-report rejection, duplicate and re-signed replay, missing ledger and concurrent claims. **A real multi-instance Postgres integration test remains required before production use.**

## Rollback and provenance

Nothing imports this experimental module into production. Delete `challenge_guard.mjs`, its test and this document to revert. Original code for this MIT repository; uses built-in WebCrypto and existing local Work Covenant functions. No code from competitor repositories has been copied.

## Single-host persistent adapter (review only, 2026-12-01)
`replay-ledger.mjs` is an opt-in Node SQLite adapter for cooperating processes using one trusted private local filesystem and the same ledger path. Explicit initialization is exclusive and never resets an existing ledger. Open fails for missing/corrupt/mismatched databases. Claims use one atomic primary-key insertion with synchronous FULL; retained claims are not automatically pruned. Pass `ledger.reserveReplayKey` to the guard, and close it when finished. Never reinitialize, restore a stale backup, or replace a ledger on failure. If the database becomes unavailable, stop acceptance. On rollback, disable the feature, preserve the ledger and verify freshness before enabling it again. Do not import this Node-specific module into Cloudflare or Supabase Edge Functions. No distributed or cross-region guarantee, no power-loss guarantee, no buyer identity/acceptance/payment claim. The ledger path and owner must be trusted; this does not protect against privileged filesystem manipulation. Permanent retention requires a storage-capacity policy. Node 22.16 local adapter tests 7/7 (including eight processes and post-commit process termination); integration and CI are separate evidence. Production multi-instance PostgreSQL, crash/restore and actual deployment rollback remain required.

## Distributed PostgreSQL review candidate (2026-12-01)
Separate PostgreSQL 17 disposable-CI bootstrap, not a Supabase migration or deployed endpoint. Private schema, non-login restricted writer role, invoker function, no public access, no writer update/delete/truncate, permanent proof-key retention. A trusted application login must be provisioned separately with only the intended writer authority; do not use a superuser or expose this function through a public Data API. All instances must point to the same authoritative primary. The pool-injected adapter awaits explicit COMMIT and refuses errors/ambiguous commits; connection timeout and pool sizing must be configured by the host. Test scope: mocked driver transaction protocol, actual disposable PostgreSQL independent sessions, transaction rollback and disable/re-enable without deleting claims. No production driver credentials, cross-region failover/replica durability, stale backup recovery, retention capacity, hosted rollback or deployment authorization. A committed claim with lost response may deny a legitimate retry; never grant acceptance on uncertainty. Do not enable until integrated against the actual restricted driver and target topology. CI must pass before any release decision.

## Complete writer pause rehearsal (review only)
The earlier function-only revoke did not block direct table insertion. The new pause-review SQL atomically revokes schema USAGE, column INSERT/SELECT, and function EXECUTE from the dedicated writer role; the resume script restores precisely those grants. CI executes both files against disposable PostgreSQL, checks direct INSERT/SELECT and function calls are denied during pause, then checks prior keys remain rejected and attempted unauthorized new keys remain unused. Before production pause, stop intake, drain in-flight transactions, verify effective privileges including inherited grants for every actual login, confirm ledger freshness, and check connection/transaction state. This is not a guarantee against administrators, other role memberships, existing transactions or stale restores. No hosted action or deployment approval.

## Combined #84/#91 source review (2026-12-01)
This draft incorporates #84 exact core and regression suite (core blob 454b9832dd1ec9456077d0dc6a815cca459cbe67, byte-identical to repository Cloudflare #86 core) alongside the existing replay adapters. New integrated tests require signed duplicate-key evidence to fail before reservation, and verify signed-zero canonical identity and same-proof re-sign replay rejection across reopened local durable ledger connections. Prior PostgreSQL and HTTP tests remain in CI. This is a combined review candidate, not production parity or deployment authorization. Do not merge overlapping PRs independently before the release decision; shared driver integration and hosted rollback remain unverified.

## Real PostgreSQL client integration (review only)
CI uses a separately installed exact direct pg@8.16.3 dependency in a temporary runner directory, a disposable PostgreSQL 17 service, and a separate restricted login inheriting only the replay writer grants. The test never targets the hosted database. Eight independent pools compete on one signed proof, a fresh pool rejects a re-signed retained proof, signed ambiguous JSON is rejected before reservation, and pause/resume is verified through actual driver calls. Transitive package versions are not lockfile-pinned by this review-only installation; no runtime dependency or production rollout is authorized. Hosted credentials, actual login privilege mapping, failover and production rollback remain separate gates.

## Stale-snapshot checkpoint rehearsal (review only)

The disposable PostgreSQL test creates an earlier row snapshot, then records a later synthetic marker using the restricted writer. An isolated read-only comparison detects the missing later marker in the populated old snapshot and distinguishes it from the authoritative fixture; the surrounding transaction is rolled back. This is not a physical restore, a complete continuity proof, an automatic release gate, or a hosted test. Do not resume acceptance based on one marker alone. A real paused restore still needs a trusted checkpoint from outside the restored database, all retained admissible claims reconciled, writer privileges verified, and an authorized resume. If that evidence is absent or ambiguous, keep acceptance paused.

## Fail-closed resume precondition (review only)

The resume script now requires an operator-supplied `ae_replay_review.expected_checkpoint` for the same PostgreSQL session. Verify and obtain it from an independent trusted record of the authoritative ledger, never from the restored candidate. The paused ledger is locked during verification and grant restoration. Missing, malformed or absent expected keys, query or lock errors leave the writer paused; the script does not delete claims. A matching key is necessary but not sufficient: reconcile all retained claims and actual writer grants in the target topology independently, and obtain authorized resume. Do not run the review SQL against hosted or production systems on the strength of this disposable test.

## Separate logical restore rehearsal (review only)

The disposable CI suite exports the complete synthetic claim rows from its primary PostgreSQL database with `COPY` and restores earlier and current snapshots into two newly created, separate loopback databases. The same review schema and pause SQL are applied in each target before import. The stale target must reject guarded resume and remain unable to write; the current target must match all independently retained fixture rows before resume, then continue to reject an existing claim and allow a fresh one. Test databases are removed at the end; the source snapshot is re-checked unchanged. No production database, credentials, backup store, physical restore, PITR or operational authorization is exercised here. Production requires independent provenance and actual topology verification.

## Full retained-ledger manifest precondition (review only)

Resume now also requires `ae_replay_review.expected_count` and `ae_replay_review.expected_digest` from the same independently trusted, quiesced reference as the checkpoint, never the restored candidate. Manifest v1 hashes all retained keys, expiries and claim times in C-collation key order with UTF-8 framing and UTC epoch microseconds. Rolling SHA-256 bounds hash memory; the review function refuses more than 100,000 rows or nonfinite timestamps and resume bounds statement and lock time. This is not a production capacity guarantee. The invoker-only helper is not granted to the writer or PUBLIC. A matching count and digest proves parity to the trusted reference, not that the reference is complete, current, or sufficient to authorize a production resume. The synthetic restore test leaves a current checkpoint present while omitting an older claim, and separately mutates a retained timestamp without changing row count; both must fail before grants return.
