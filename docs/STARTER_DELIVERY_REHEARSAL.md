# Starter integration delivery rehearsal

Synthetic only. No client engagement, contract, network request, private data, credential, charge or payment is required.

## Rehearse the technical delivery

From the repository root, use the existing [matrix demo](../examples/matrix-demo/README.md) with its published example policy digest:

```sh
python3 buyer-gate/check.py examples/matrix-demo/policy.json --root examples/matrix-demo/pass --policy-sha256 ae7d7d0a4f151cd4e6751b035e945ea0559917aa5afa08413dad1fc3bc992b38
python3 buyer-gate/check.py examples/matrix-demo/policy.json --root examples/matrix-demo/fail --policy-sha256 ae7d7d0a4f151cd4e6751b035e945ea0559917aa5afa08413dad1fc3bc992b38
```

Expected exit codes: 0, then 1. The second fixture skips the required repair case. Run the packaged CLI regression with `python3 -m unittest discover -s tests -p 'test_buyer_gate_starter_delivery.py' -v`.

These are declared synthetic case values, not evidence that external tests ran. The example policy digest is published alongside the fixtures; it is NOT an independent real buyer pin.

For a generated scaffold, run the local delivery reporter:

```sh
python3 tools/starter_scaffold.py --output buyer-gate-starter
python3 tools/starter_delivery.py \
  --scaffold buyer-gate-starter \
  --json-out starter-delivery-report.json
```

The reporter writes a reproducible JSON handoff. Its policy digest is computed
from the same local file for rehearsal; it is **not** an independently held
buyer pin. It does not verify buyer identity, execution, source freshness,
independent provenance, or payment.

## Human handoff checklist for a future engagement

- Confirm one public repository, one workflow, up to three measurable predicates and the agreed exclusions.
- Obtain the buyer's independent written approval of the policy and separately retained digest. Do not accept a producer-controlled replacement.
- Record the reviewed action commit, workflow permissions, synthetic success and failure results, and instructions for reproduction/removal.
- Ask the buyer to independently review the results; record unresolved failures without calling them accepted.
- Before starting paid work, confirm lawful seller status, contracting, invoicing and permitted payment method. Do not request cryptocurrency through this rehearsal.
- Do not mark the engagement accepted, invoiced or paid without separate evidence of those events.

The [starter scope](STARTER_INTEGRATION_OFFER.md) is indicative only. The free gate remains available independently of the proposed integration fee.
