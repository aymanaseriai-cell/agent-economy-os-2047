# Buyer-Pinned Agent Acceptance Gate — free, local integration

A technical **buyer-controlled policy gate** that can run in CI when an AI coding agent submits files. **The buyer defines requirements first, and independently pins the SHA-256 of the policy bytes.** A producer modifying both the output and policy without updating that separately held digest causes a FAIL.

This is an opt-in open-source integration from Agent Economy OS 2047. It is not a new protocol standard, not source-custody verification, not independent buyer identity verification, and not a paid SaaS service. Hash consistency alone **cannot** prove real execution, external freshness, independent provenance, legal acceptance, or revenue.

## 1. Run the example locally (zero keys/dependencies)

Use Linux with Python 3.10+ and POSIX directory-descriptor support. The candidate fails closed if required secure filesystem operations are unsupported. Run from a trusted checkout.

```bash
REPORT_DIR=$(mktemp -d)
POLICY_SHA=$(sha256sum examples/buyer-gate/policy.json | cut -d' ' -f1)
python3 buyer-gate/check.py examples/buyer-gate/policy.json \
  --policy-sha256 "$POLICY_SHA" \
  --root examples/buyer-gate \
  --json-out "$REPORT_DIR/buyer-gate-report.json"
printf 'Report directory: %s\n' "$REPORT_DIR"
python3 -m unittest discover -s tests -p 'test_buyer_gate*.py' -v
```

**Important:** The above command computes a hash from the SAME checkout, so it is only a **smoke test**. For adversarial producer changes, a buyer/reviewer must separately approve and pin the hash **before** accepting the agent's output, ideally in a protected workflow or independent trusted checkout.

Each invocation needs a **new report filename** in an existing trusted directory outside the submitted output tree. The gate rejects an existing destination rather than overwriting it; retain prior reports separately. Do not remove a report just to make a retry pass. A successful exit does not make the report signed or immutable.

For a complete synthetic pass/fail example with a separately documented policy digest, see the [offline matrix demo](../examples/matrix-demo/README.md). No account, API key or payment is needed.

## 2. Use in GitHub Actions

This action works in a separately configured buyer CI job. The workflow must check out the repository's data and provide a **protected**, out-of-band approved policy digest:

```yaml
name: Buyer acceptance gate
on: [push, pull_request]
permissions: { contents: read }
jobs:
  evidence:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          persist-credentials: false
      - uses: aymanaseriai-cell/agent-economy-os-2047/buyer-gate@YOUR_REVIEWED_COMMIT_SHA
        with:
          policy: .buyer/approved-policy.json
          policy-sha256: YOUR_SEPARATELY_PINNED_POLICY_SHA256
          root: .
          report: ${{ runner.temp }}/buyer-gate-${{ github.run_id }}-${{ github.run_attempt }}.json
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: technical-buyer-gate-report
          path: ${{ runner.temp }}/buyer-gate-${{ github.run_id }}-${{ github.run_attempt }}.json
```

Use a trusted, isolated buyer-controlled runner and workflow; do not execute producer-controlled scripts before this check or allow the producer to alter the report directory. The example uses a distinct report path per run attempt.

Replace both placeholders with a code commit SHA you reviewed and a buyer-controlled policy digest. When using the compatibility root action, specify both policy inputs or neither; an incomplete pair must fail rather than fall back to legacy hash-only mode. Do not trust a pin that an untrusted PR can freely change along with the policy, do not treat a PR's own workflow as buyer authorization, and do not call this a production supply-chain security certification.

## 3. Supported bounded predicates

`file_exists`, `file_sha256`, `json_pointer_equals` (RFC 6901 JSON pointer), and `text_contains`. JSON numbers/booleans are not interchangeable. Paths are relative, within the declared root, and symbolic-link artifact paths and hard-linked input files are rejected (including otherwise legitimate hard links). Individual artifacts max 4 MiB; up to 30 requirements and 64 KiB policy. No execution of submitted code, modification of input files, external API calls, signature creation, payment handling, wallet transactions or hidden network requests. The CLI can create a new report and append a GitHub Actions job summary when configured.

The JSON report always keeps `buyer_identity_verified=false`, `agent_execution_verified=false`, `source_freshness_verified=false`, `independent_provenance_verified=false`, and `payment_verified=false` even if `local_checks_passed=true`. The gate assumes a trusted root and output directory. Mount aliases and all transient filesystem races are not guaranteed to be detected. Race-free filesystem attestation or author identity is outside this beta.

## 4. Business relevance

This is **a free technical pilot primitive**, not evidence of adoption or monetization. For a first evaluation, use the [pinned v0.1.0 synthetic trial and feedback instructions](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/112). That released beta is separate from this review candidate: use only its bundled synthetic files, a new report filename, and its documented limits. Do not post confidential artifacts or send payment. A local result does not establish independent approval, a commercial agreement, or production readiness.

The bare CLI example above describes this review candidate. The separate offline marketplace package requires Python 3.12+ on POSIX; do not infer package compatibility or publication from a bare CLI smoke test. No purchase or account is required for the pinned local trial.

### JSON resource budget (review candidate)

JSON equality checks reject more than 100,000 structural markers (opening string quotes and punctuation outside strings) before decoding. This is an additional compatibility limit: valid JSON within the byte limit can now be rejected with `JSON_STRUCTURE_LIMIT_EXCEEDED`. Malformed pointer escapes are rejected during policy preflight. Recoverable parser memory errors produce `JSON_RESOURCE_EXHAUSTED`; this is not a universal memory guarantee and cannot handle OS termination or interpreter startup failure. Use a supervised Linux runner with independent time and memory limits. Re-review policies and large structured artifacts before adoption. This change does not establish independent security approval.
