# Offline compatibility evidence demo

Synthetic fixtures only. Requires Python 3; no API keys, network or payment. From repository root run:

```sh
python3 buyer-gate/check.py examples/matrix-demo/policy.json --root examples/matrix-demo/pass --policy-sha256 ae7d7d0a4f151cd4e6751b035e945ea0559917aa5afa08413dad1fc3bc992b38
python3 buyer-gate/check.py examples/matrix-demo/policy.json --root examples/matrix-demo/fail --policy-sha256 ae7d7d0a4f151cd4e6751b035e945ea0559917aa5afa08413dad1fc3bc992b38
```

Expected exit codes: 0 and 1 respectively. The second fixture records a skipped required repair case. The gate checks declared JSON values, not whether the underlying tests really ran. The sample pin is illustrative; a real buyer must independently approve and retain their own policy digest. No source freshness, execution provenance, buyer acceptance, or payment is verified.
