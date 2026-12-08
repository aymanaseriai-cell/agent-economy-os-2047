# Sample cutover verdict: duplicate order confirmation

> Fictional Buyer Gate example. This report shows the proposed deliverable, not a customer result, security certification, quote, or approval to switch a real system. No data uploads or payments are accepted here.

**Decision: HOLD.** Keep the current workflow as the only sender until the replacement stops issuing a duplicate customer confirmation. Both workflow reports show order `DEMO-318`, item A, $50, delivered. The reports agree; the outgoing effects do not.

| Evidence | Expected | Replay observation |
|---|---|---|
| Final order state | Both reports agree | Both show `DEMO-318`, item A, $50, delivered |
| Customer confirmations when both workflows process the order | One confirmation total | Old workflow: sent; replacement workflow: sent. **Two total.** |
| Comparison fixture with suppression enabled | One confirmation total | Old workflow: sent; replacement: suppressed. **One total; passes this check only.** |

**Why it matters:** Comparing the final rows alone would miss the second confirmation. We did not measure real customer impact, prove a root cause, or test production.

**What the migration owner can do next:** In an authorized test environment with a non-delivering message sink, designate one sender or apply a shared duplicate rule for order ID and event type. Replay the same order, then test a retry and delayed arrival with the same expected count. Confirm that a different order still receives its own confirmation. Record each expected and observed action. Retry, late-arrival, and second-order checks are proposed here, not performed in this sample.

**What a scoped engagement would hand back:** One workflow, a decision memo with the rule agreed in advance, a minimal event trace with confidential values removed, the first failed check (if any), and exact rerun instructions. The customer decides whether to proceed. Start with fictional data; agree separately on permissions and evidence before handling a real case. No system changes are included.

**Reproduce the example:** [Open Cutover Replay](https://aymanaseriai-cell.github.io/agent-economy-os-2047/cutover-replay.html), choose a decision, reveal the first replay, then select the suppressed variant. The two downloadable JSONs contain the outcomes above. [Free trial and optional feedback](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/112).
