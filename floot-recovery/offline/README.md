# Verify two Buyer Gate preview receipts offline

From a local checkout of this review branch, run either command. Requires Python 3 and no Floot account, network connection, key or dependencies.

```sh
python3 floot-recovery/offline/verify-receipt.py floot-recovery/offline/pass.json
python3 floot-recovery/offline/verify-receipt.py floot-recovery/offline/fail.json
```

Both should exit zero because both match the pinned reference fixtures. The first says `MATCH: expected synthetic PASS`; the second says `MATCH: expected synthetic FAIL` because the required repair test is skipped. A mismatched receipt or fixture exits 1.

The receipts are exact synthetic responses from the unpublished Floot Recovery demo. The independent Python command pins the policy and both artifact hashes and recomputes the expected declarations. It does **not** validate arbitrary customer receipts, signatures, origin, evidence of actual execution, buyer acceptance, or payment. Do not upload or send customer records here. The [canonical Buyer Gate tutorial](../../examples/matrix-demo/README.md) covers the original local gate.
