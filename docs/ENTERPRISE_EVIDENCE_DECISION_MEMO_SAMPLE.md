# Enterprise Evidence Decision Memo

**AEONOMY | Illustrative deliverable · synthetic data only · review-only sample**

Decision: HOLD pending buyer-controlled evidence. A passing checksum alone is insufficient for a buyer’s acceptance.

## 1. Evaluation boundary

Workflow: accept an AI-generated handoff report only if saved bytes match the declared checksum and the acceptance criterion defined by the buyer is independently supported. This sample illustrates one bounded decision using the published v1.1 regression fixture; it does not evaluate a real customer or production workflow.

## 2. Evidence and negative cases

Baseline: saved integrity PASS; lexical alias uniqueness PASS; independent anchor NOT_PROVEN; current source freshness UNVERIFIED_SOURCE_FRESHNESS. The matching checksum proves byte consistency only.

Changed file, unchanged declared digest: saved integrity FAIL; independently trusted reference NOT_PROVEN; source freshness UNVERIFIED_SOURCE_FRESHNESS; lexical aliases PASS. Reject the inconsistent saved claim.

Changed file and matching declared digest, inconsistent separate reference: saved integrity PASS; independent anchor FAIL; source freshness UNVERIFIED_SOURCE_FRESHNESS; lexical aliases PASS. HOLD even though the file matches its own supplied checksum.

All three illustrative verdicts are recorded expectations from the pinned public fixture; the cited historical CI is not a new execution or an independent attestation of the report.

## 3. Acceptance decision and next action

Do not accept the handoff solely because bytes match a digest. Ask the buyer to designate the relevant acceptance criterion and an independently controlled evidence source. Review the observed evidence against that criterion, then repeat the applicable negative test. Record the decision and remaining gaps.

## 4. Reproduce the example and assess fit

Source: [pinned regression fixture](https://github.com/aymanaseriai-cell/agent-economy-os-2047/blob/d8fa41120ab33f844426051aab35894e34c26824/fixtures/handoff-claims-v1/README.md), [exact expected verdicts](https://github.com/aymanaseriai-cell/agent-economy-os-2047/blob/d8fa41120ab33f844426051aab35894e34c26824/fixtures/handoff-claims-v1/handoff_claims_v1_1.json) and [historical CI](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/runs/44867492898). The fixture provides local reproduction commands with no credentials, payment or live data.

[Pilot scope](https://github.com/aymanaseriai-cell/agent-economy-os-2047/blob/0551e6f2c6c20e1b71e640e4925e4a1b65ec5b1f/docs/ENTERPRISE_EVIDENCE_PILOT.md): one mutually agreed public or synthetic workflow, one observable failure, evidence inventory, applicable negative tests, local fixture if feasible, and a written limitations report.

Indicative budget: USD $750, nonbinding and subject to agreed scope, identity, invoicing, payment channel and acceptance terms. Start with a non-sensitive, [free evaluation worksheet](https://aserivo.com/buyer-gate/enterprise-evaluation-worksheet/).

Not established: independent custody, live source freshness, actual task execution, buyer authorization, production security, legal certification, payment, customer acceptance or revenue. No customer data is included.
