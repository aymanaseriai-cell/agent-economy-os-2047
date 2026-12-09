# Commercial release gate — 29 November 2026

Status: free scope discussion only. No paid order or payment request is authorized by this document.

## Confirmed evidence

- The main website build and CI succeeded for the preceding release: [CI](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/runs/46278254206), [Pages](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/runs/46278254000).
- [Unsigned wallet audit](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/runs/46278837512): three HTTP 402 challenges; all three payee comparisons failed; zero purchases; payment release false.
- The private staging inquiry function has forced RLS and bounded input. The managed connector returned 403 earlier; the protected V5 verification subsequently passed authenticated HTTP insertion, replay and cleanup in [run 46296433693](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/runs/46296433693). See [preview verification](ENTERPRISE_INQUIRY_PREVIEW.md).
- No confirmed paying customer or revenue is established by these checks.

## Live inbound smoke tests — 29 November 2026

Reviewed main revision: `410a89a060f19160c2c9c4079c94bbb4e2fe5377`. [Main CI](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/runs/46286525663) succeeded, and Pages reported this revision built without error. These checks establish specific public GitHub automation behavior, not successful HTTP storage in the private Supabase preview.

| Internal QA | Observed result |
| --- | --- |
| [#142](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/142) | Free Buyer Gate help; no incidental repository audit or paid pitch. |
| [#143](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/143) | Own public repository checklist, seven presence signals, 100/100; not a security rating. |
| [#145](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/145) | Nonbinding USD 49 starter scope; no invoice or payment request. |
| [#144](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/144) | Nonbinding USD 750 enterprise scope; no invoice or payment request. |
| [#146](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/146) | Free synthetic reference-contradiction diagnostic; input context not echoed, no commercial pitch; freshness remained unverified. |

All five issues were explicitly labeled internal synthetic QA and closed after verifying the automated response. Exclude them from customer, adoption and revenue counts. No third-party outreach, payment, or real customer data was involved. Do not repeat public test issues solely to increase activity metrics.

### Owner-dependent blockers

- Original deployed project: recover legitimate administrative access to the existing project via its owner account. Do not redirect traffic or weaken authorization to bypass access.
- Private staging: authorized HTTP insertion and replay passed; remaining gates include HTTP throttling, safe public intake design, privacy, monitoring and legacy key migration. No secret values in chat or logs.
- Paid release: confirm legal business status, authorized payment channel and the real server-side payment hold. Until then use only the free workflow and nonbinding scope discussion.
- Acquisition: require genuine external opt-in and independently confirmed settlement before counting paid customers or revenue.

## Independent free-service continuity path

The Pages deployment and repository automation can serve the verified free audit, synthetic challenge and offline Buyer Gate without the inaccessible legacy Supabase project or Floot site. The controlled design-partner page links only to that independent free path; this does not shut down, migrate or recover the legacy service. The prior links are retained in Git history. Payment solicitation and private contact collection remain paused.

Recovery inventory as of 29 November 2026: the accessible Supabase project contains two RLS-enabled public tables (enterprise inquiries, with zero rows at review; and payment receiving configuration) and two active preview Edge Functions (bountytruth-preview and enterprise-inquiry-preview). The repository contains source for the enterprise preview and the historical Bounty Truth and Work Covenant services. Do not assume those files represent every legacy deployed function or any historical database data. Before recreating other functions, verify licensing, data ownership, dependencies, deployment configuration, tests and permitted cost. Do not copy or activate historical payment routes. The dedicated temporary environment secret was removed after successful verification. Any new authorized smoke run needs a securely supplied current key. Never expose a secret value in a public workflow or repository.

## Payment evidence: configuration is not settlement

Read-only recheck, 4 December 2026: the accessible recovery project lists three preview functions and no deployed payment handler in that inventory. A receiving configuration row exists in the recovery project; its enabled flag and a matching configured recipient are configuration evidence only. Neither proves that a public quote uses that configuration or that the legacy service has stopped. The historical unsigned audit linked above is evidence of a mismatch at the time of that run, not a current settlement test.

| Stage | Evidence required | Status |
| --- | --- | --- |
| Configuration | Expected network, token and separately confirmed receiving destination match configuration; never publish receiving account details in this checklist. | Configured only |
| Route | Authorized inventory ties the exact checkout handler and discovery URL to reviewed source and the approved configuration. | Not verified |
| Quote | Authorized signature-free check of the candidate route verifies network, token, recipient and quoted amount; no credentials or payment are sent. | Not verified on an approved candidate |
| Settlement | Authorized non-production end-to-end evidence shows reconciliation of an actual test receipt to its order without double-crediting; test receipts are not revenue. | Not verified |
| Release | Lawful contracting and receipt path confirmed, required reviews complete, rollback and a verified server-side hold in place. | Hold |

Do not route buyers to legacy URLs or send funds to prove a stage. Candidate test activity, an enabled database flag, a successful monitoring check and money actually settled are different events.

## Before issuing any binding quote or payment instructions

- [ ] Confirm business registration/status, tax and invoicing obligations with a qualified Moroccan adviser.
- [ ] Confirm a permitted payment channel and settlement documentation with an authorized bank or intermediary; for export services, confirm applicable contracting, currency and repatriation requirements.
- [ ] Agree scope, customer identity, acceptance criteria, delivery, cancellation and dispute terms separately.
- [ ] Protect any confidential client data through a suitable authorized private channel.
- [ ] Recover authorized administrative access to the legacy project; verify actual deployed payment and discovery controls. The public documentation hold is not an enforced server shutdown.
- [ ] Verify the intended production intake with authorized synthetic data and cleanup, monitoring and rollback.
- [ ] Keep records of actual invoices, bank settlement and fees before claiming revenue.

Official Moroccan reference points (checked 29 November 2026):
- [Financial authorities' warning regarding virtual currencies, 15 October 2026](https://www.oc.gov.ma/ar/actualites/nouvelle-mise-en-garde-des-autorites-financieres-contre-lutilisation-des-monnaies)
- [Office des Changes: export of services](https://www.oc.gov.ma/fr/personnes-morales/exportations-de-services)
- [Office des Changes: 15 October 2026 clarification on virtual currencies](https://www.oc.gov.ma/fr/actualites/communique-mise-au-point-au-sujet-de-lutilisation-des-monnaies-virtuelles)
- [Office des Changes: current export FAQ](https://www.oc.gov.ma/fr/faq?active=1107&field_categorie_target_id=31)

The current export-of-services page and FAQ state a general 90-day repatriation period from service delivery. An older page citing IGOC 2013 states 60 days and must not be used as current guidance. Confirm applicability and any exceptions with an authorized Moroccan intermediary before contracting.

These are preliminary operational safeguards, not an individualized legal or tax opinion. Do not assume the references establish eligibility for a particular legal form or provider.

Until the applicable gates pass: free open-source tools and public non-sensitive scope discussion only; do not collect payments, disclose secrets, or send private data through GitHub Issues.

## Fiat receiving readiness — review-only, 8 December 2026

Keep legal and payment release on hold until final registration/status, permitted service category, tax/invoicing requirements, bank-approved receiving route and settlement documentation are verified privately. Filing an application is not approval. No legal identification numbers, bank account details, documents, customer identities or financial records belong in this public repository. No price, invoice number or binding request is issued by this rehearsal.

The separate offline test `tests/test_fiat_invoice_reconciliation_rehearsal.py` uses only fictional USD full-amount invoice and bank-credit records. It tests currency/payer/beneficiary/amount matching, gross-minus-fee equals net, rejection of unconfirmed or conflicting evidence, and idempotent atomic settlement references under concurrent retries. No network or payment calls; no FX, partial payments, chargebacks or real bank authentication. Those cases require a reviewed design before real use. Real invoices, tax treatment, withholding, FX conversion, bank statements and receipts require separate authorization and confidential recordkeeping. Tests are not revenue or legal clearance. See #98 and retain the existing hold.

A separate synthetic full-reversal rehearsal preserves the historical credit and appends a uniquely identified reversal linked to the exact original credit and invoice terms. It excludes reversed credits from the synthetic active-credit totals and tests replay and concurrency. This deliberately assumes all original fees are reversed, rejects out-of-order reversal notices until the credit exists, and does not support partial reversals, retained fees, new credits for a reversed invoice or authenticated bank records. Neither historical nor active fixture totals may feed real revenue or settlement reporting; a separately reviewed accounting policy and authenticated provider evidence remain mandatory.

    python3 -m unittest discover -s tests -p 'test_fiat_invoice_reconciliation_rehearsal.py' -v
