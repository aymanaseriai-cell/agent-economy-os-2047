# Enterprise inquiry preview

Status: pre-production, not a public intake service.

The enterprise inquiry preview is a server-to-server intake service. Never place a Supabase secret or service-role key in browser code, repository files, or public logs. The production website has not been switched to this preview.

## Data contract

POST JSON with organization (2–120 characters), contact_email (3–254 characters), buyer_type (agent_builder, marketplace, fintech, wallet_provider, strategic_buyer, technology_partner, other), agent_volume_band (exploring, 1-99, 100-999, 1000+), use_case (30–1000 characters), and consent_for_reply (true). The optional website honeypot must remain empty.

Expected responses: 202 accepted_if_new (including duplicates), 400 invalid JSON, 403 unauthorized, 405 unsupported method, 413 oversized payload, 422 invalid input, 429 rate limited, 503 storage unavailable.

## Verification record — 2026-11-28

- Private inquiry table created with RLS and no direct anonymous or authenticated-user access.
- Synthetic database insertion, duplicate rejection, per-email throttling and service-role access tested successfully.
- Preview version 3 deployed. Unauthorized requests returned 403. An authorized invalid request using modern server authentication returned 422.
- Successful storage through the deployed HTTP endpoint remains unverified. No synthetic rows remained after the earlier attempt.
- No real customer, revenue, production cutover, or payment integration is established by these tests.

## Verification record — 2026-11-29

- PR #129 passed both CI jobs and was merged. The preview now caps streamed request bodies at 8192 UTF-8 bytes and rejects malformed UTF-8.
- Preview V4 is active, and deployed source was compared with merged GitHub source. The existing server-side authorization setting was retained.
- At the time of the V4 deployment, the public design-partner page pointed to the existing, different Supabase project and endpoint; the later frontend intake hold is described below. Do not change the destination until a public intake boundary is designed and verified.
- Database metadata confirmed forced RLS and no anonymous or authenticated SELECT or INSERT grants for enterprise_inquiries. Successful authorized HTTP storage remains unverified.

## Modern-only authorization hardening

The revised staging handler intentionally removes the legacy service-role JWT fallback and accepts only the exact default modern server secret via the apikey header. The smoke client also rejects legacy JWTs. This is application-level hardening, not project-wide revocation of a legacy credential. V5 was deployed and the deployed source matched the merged revision. Review legacy dependencies and rotate/revoke compromised credentials via Supabase's documented project-wide process. No credential values belong in this repository. The live authenticated storage test passed as recorded below.

## Release gate

- [x] From a trusted server-side environment, test a synthetic valid request, verify exactly one stored row, replay the request, and verify it still has one row. Clean up synthetic data.
- [x] Verify consent rejection, oversized input and malformed UTF-8 through HTTP.
- [ ] Verify per-email throttling through HTTP; database-only and offline checks do not satisfy this gate.
- [ ] Design a public intake endpoint with independent abuse prevention and bounded request processing. Do not expose privileged credentials or repurpose the private preview directly from the browser.
- [ ] Review privacy notice, data retention/deletion, consent, and applicable legal requirements before real customer collection.
- [ ] Test staging website integration and rollback before switching the live form.
- [ ] Confirm monitoring and a safe operational cost limit.

Keep the existing production backend configuration unchanged until these gates pass.

## Temporary public-page intake hold

The GitHub Pages design-partner page uses a static, non-collecting contact notice instead of the previously unverified private inquiry form. Its content security policy blocks scripts, connections and form submissions. The only inquiry route advertised there is the existing public, non-sensitive GitHub service request, with an explicit privacy warning. This change does not delete or disable the legacy server endpoint, change Floot, or establish successful private HTTP storage. Restore a private form only after the release gate above is verified, including privacy and retention requirements. The prior form implementation is retained in Git history for review, not as a live fallback.

## Transaction-only database regression — 29 November 2026

Executed the complete [staging SQL regression](sql/enterprise_inquiries_transaction_qa.sql) on the authorized staging project. The service role accepted valid synthetic rows, rejected a duplicate and a consent violation, and rejected a fourth distinct inquiry for the same synthetic email inside an hour. Exactly three rows existed before the intentional subtransaction rollback. An independent query subsequently returned zero total inquiries, zero leftover QA rows, and a disabled primary payment configuration. Both public tables had RLS enabled; inquiry RLS was forced; anonymous and authenticated roles had neither SELECT nor INSERT privileges on either table. The two security-advisor findings were informational notices for RLS without policies, consistent with intentionally private tables.

This is evidence of database constraints under the tested role, not authorization through a deployed HTTP function or public-intake readiness. Run only in the authorized staging SQL editor or management connection, as one complete script; ensure the execution result has no preceding errors. Never run against the inaccessible original project. No real customer data, payment or credentials were used.

## Read-only authentication diagnostic

Before authorizing synthetic inserts, run `python3 automation/enterprise_inquiry_smoke.py --diagnose-staging` from a trusted private terminal. Supply the project's default server secret via hidden input or the private environment variable described below. This uses three GET probes: unauthenticated function rejection (401 or 403), authorized function method rejection (405 with the handler's expected response), and an authorized Data API query for a random nonexistent synthetic address (200 with an empty list). No writes occur. The output contains only statuses and booleans. A failed function probe with a successful Data API probe points toward the function's credential mapping; successful function authorization with failed Data API access points toward the Data API configuration or credential. Neither result alone proves successful storage. Transport failures remain unverified. See [Supabase function authorization](https://supabase.com/docs/guides/functions/auth) and [API-key header guidance](https://supabase.com/docs/guides/functions/auth-headers). Never share the credential itself. Only run the write/replay smoke mode when the diagnostic passes.

## Trusted staging smoke test

The optional `python3 automation/enterprise_inquiry_smoke.py --run-staging` script targets only the accessible preview project. Run it only from an authorized private terminal with its default server secret supplied via the environment variable `AE_STAGING_SECRET_KEY` or hidden terminal input. Never put the key in a command argument, browser, chat, repository or shared CI log. Use only the default modern server secret in the apikey header. Legacy JWT keys are no longer supported by the revised handler and smoke client. The test creates a random synthetic example.invalid address, checks unauthenticated and consent-denied cases, rejects an 8193-byte synthetic request and malformed UTF-8 inside an otherwise valid JSON string, verifies successful insertion and duplicate suppression, and attempts exact-row cleanup in finally. It reports only check results, not credentials or response bodies. If cleanup fails, it prints the synthetic address for targeted operator cleanup. No production switch, payment or real customer data is involved.

On 29 November, a managed connector invocation using its service-role mode returned 403, and a targeted database query found zero test rows. This does not establish a server-side auth defect; the connector's actual credential/header mapping was not established. Existing authorization remains unchanged. The standalone script has offline tests; a successful authorized live smoke test remains outstanding until executed in a trusted environment.


## Optional protected GitHub-hosted verification

A dedicated `staging-intake` environment is intended for a single owner-approved verification run. It restricts deployment to main and requires owner review. The manually dispatched workflow uses an immutable previously tested commit of the smoke client, no third-party actions, no repository token permissions, and no user-supplied command inputs. It runs the read-only diagnostic first and runs the synthetic insert/replay/cleanup only if that diagnostic succeeds. No schedule, pull-request trigger, secret output, or artifact upload is configured.

Before using it, review the exact workflow and pinned source, environment protection settings, and trust in GitHub-hosted runners. If the owner chooses this route, add the current default modern server secret directly to the protected environment through GitHub's secure secret settings under the name `AE_STAGING_SECRET_KEY`. Do not place it in a workflow input, issue, chat, repository file, or logs. Approve only the reviewed run and remove the environment secret after verification. This is optional; the private terminal procedure remains preferred if available. Do not supply the exposed legacy JWT. An environment without the secret must fail before making any authorized call.

A successful live test requires actual execution, as documented below. A protected environment is not an alternative to project-wide revocation of compromised credentials.


## Verified V5 live smoke — 29 November 2026

[Protected workflow run 46296433693](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/runs/46296433693), pinned smoke client at `9fe3089fdb6c34f12c384f1d680528898c64115e`, completed successfully: anonymous rejection, authorized method rejection, authorized Data API access, consent/size/UTF-8 rejection, valid 202 insertion, exact row count 1, replay and unchanged row count, exact-row cleanup. An independent administrative SQL query confirmed zero total inquiries, zero synthetic rows, forced RLS and disabled payment configuration. The temporary GitHub environment secret was deleted after the run; the duplicate run was cancelled. No customer data or payment involved.

The expanded smoke client additionally submits two distinct inquiries for the same synthetic address and checks that a fourth distinct inquiry receives HTTP 429 and does not increase the row count beyond three. These new assertions require a new reviewed protected run with a current server secret; the earlier successful run did not test them. PR #158 updated the protected workflow to pin the reviewed extended client at `9ccb6cf792a263727927c0762f6c1cd5b18f014d`. A fresh authorized live run remains necessary.

Legacy API key enablement was checked and remains enabled at project level. The other staging function, bountytruth-preview V1, has gateway JWT verification enabled. Do not claim project-wide revocation or change that gateway setting without a dependency and authentication migration review. See [official migration guidance](https://supabase.com/docs/guides/getting-started/migrating-to-new-api-keys). This is not a public intake release.


## Additional staging database security evidence — 29 November 2026

- A transaction-only normalization check accepted three distinct inquiries for a synthetic address using mixed letter case and surrounding whitespace, rejected a normalized duplicate and a fourth normalized inquiry, and accepted an independent synthetic address. The transaction was rolled back.
- Four independently submitted management SQL calls used the service role, a bounded lock/statement timeout and different synthetic use cases for the same address. Three committed and one failed with SQLSTATE P0001, inquiry rate exceeded. The observed committed count and distinct case count were both three. Exact scoped cleanup deleted those three rows; an independent query returned zero remaining synthetic rows and zero total inquiries. Concurrent dispatch was used; actual transaction overlap was not measured. This is not an HTTP load test or proof for every isolation level.
- Live trigger source uses a transaction-scoped advisory lock derived from the normalized email, and the normalized email/created_at index is present.
- The privilege audit returned no SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES or TRIGGER permissions for anon or authenticated on either enterprise_inquiries or payment_receiving_config. RLS is enabled on both tables and forced on enterprise_inquiries.
- Service role retains all seven table permissions and has BYPASSRLS. This is why a compromised legacy credential is still a project-wide concern, even when the V5 handler rejects it. A least-privilege review must determine the supported requirements before changing grants, including the authorized synthetic cleanup and any administrative dependencies.
- Security advisors reported two INFO findings, both RLS enabled without a policy on intentionally private tables. No public policies were introduced.
- Aggregated V5 and earlier preview request logs now show two POST 202 responses and expected negative statuses. No bountytruth-preview events appeared in the available query window; this does not establish that no client depends on it.

Outstanding: the extended HTTP rate-limit test with the reviewed protected workflow; project-wide legacy key disablement after confirming dependencies and migrating bountytruth-preview gateway authentication; privacy, abuse protection, monitoring and legal release gates. The successful first HTTP run did not test the fourth distinct request. No payment settings or grants were changed by this audit.
