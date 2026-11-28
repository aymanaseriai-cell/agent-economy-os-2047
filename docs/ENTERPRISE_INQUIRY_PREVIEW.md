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

## Release gate

- [ ] From a trusted server-side environment, test a synthetic valid request, verify exactly one stored row, replay the request, and verify it still has one row. Clean up synthetic data.
- [ ] Verify consent rejection, oversized input, and throttling through the HTTP endpoint.
- [ ] Design a public intake endpoint with independent abuse prevention and bounded request processing. Do not expose privileged credentials or repurpose the private preview directly from the browser.
- [ ] Review privacy notice, data retention/deletion, consent, and applicable legal requirements before real customer collection.
- [ ] Test staging website integration and rollback before switching the live form.
- [ ] Confirm monitoring and a safe operational cost limit.

Keep the existing production configuration unchanged until these gates pass.
