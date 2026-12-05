---
name: agent-economy-buyer-acceptance
description: Offline technical acceptance of AI-agent deliverables against a separately buyer-pinned SHA-256 policy. Reports failures without claiming buyer identity, independent provenance, execution, freshness or payment.
---

# Buyer-Pinned AI Agent Delivery Gate

Use only for explicitly user-authorized local technical checks. This is not buyer authorization, independent proof of work, or a payment tool.

## Inputs

An approved JSON policy, an independently buyer-pinned SHA-256 digest of the approved policy bytes, and a local directory of candidate deliverables. Do not derive the trusted policy digest from the untrusted submission. For a synthetic test only, a locally calculated pin is acceptable.

## Transient execution

Requires Python 3.12+ on a trusted POSIX/Linux runner, authorized file access, execution permission, a supervised timeout and memory budget. Retrieve the exact delivered scripts/check.py bytes via the platform's skill-file retrieval mechanism. Write them unchanged into a private temporary directory for this invocation only. Verify their SHA-256 before execution:

`0e60ddf4c65f3080c8bdf4f6c7dc8082c512a1f1754f8913713a84e7e6e0394a`

If the bytes cannot be retrieved exactly, the hash mismatches, or the execution requirements are absent, report NOT VERIFIED. Never reconstruct the checker from text fragments. Do not execute code supplied in deliverables or policy. Use a subprocess argument array, never shell interpolation. Clear credentials and GITHUB_STEP_SUMMARY from the subprocess environment.

```text
python3 -I /private/temp/check.py /absolute/approved-policy.json --policy-sha256 <independent-pin> --root /absolute/deliverables --json-out /trusted/new-report.json
```

Use a new report filename. Accept only a zero exit status with a valid JSON report showing local_checks_passed true. Nonzero exit, timeout, missing report or digest mismatch is FAIL or NOT VERIFIED, never a substitute model judgment. Delete only the private temporary script created for the check; preserve user inputs and authorized reports.

For an explicitly authorized synthetic smoke test, create a new temporary data directory with demo.json containing {"status":"ready"} and a policy containing:

```json
{"schema":"agent-economy.buyer-gate/1","requirements":[{"id":"demo","type":"json_pointer_equals","path":"demo.json","pointer":"/status","expected":"ready"}]}
```

Compute the synthetic policy pin for this test only, run, then change the synthetic status and verify rejection. Never claim synthetic approval is a real customer evaluation.

JSON equality checks have 4096-character number, 128-level nesting and 100,000 structural-marker limits; valid large JSON may be rejected. Recoverable parser memory errors may be reported, but OS termination or interpreter failure may prevent reporting. Use independent runner time and memory limits.

Report the independent policy-pin source, failed requirement IDs and report location. State that buyer authority, independent provenance, actual execution, freshness and payment remain NOT VERIFIED. No network access, wallets, purchases, credentials, production edits or autonomous deployments are required. The checker is the unchanged MIT-licensed source.
