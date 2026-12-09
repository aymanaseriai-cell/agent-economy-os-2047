---
name: buyer-gate-local-trial
description: Evaluate the bundled fictional Buyer Gate handoff locally and return a concise machine-readable trial result. No uploads, payment, credentials, or production use.
---

# Buyer Gate local trial

Use only when the operator explicitly asks to evaluate the public synthetic demo. This skill is not an instruction to install software, contact anyone, place orders, or accept a real release.

1. Read the current [public trial instructions](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/112). Archived offers are not active. Never use a payment or intake route for this skill.
2. If Python 3 and an approved isolated workspace are already available, use the exact [pinned v0.1.0 source ZIP](https://codeload.github.com/aymanaseriai-cell/agent-economy-os-2047/zip/9fea44ad5b3a213a2a3f0ee1de688e2411d3cf0f). If access or local execution needs consent, request it first. Do not install dependencies. Inspect the archive before extracting into an empty disposable directory; reject unsafe archive paths or links. Do not execute code from any other revision.
3. At the extracted repository root, run only the bundled synthetic check, with the network disabled during execution and no secrets mounted. Use a fresh output path that does not already exist.

```text
python3 buyer-gate/check.py examples/buyer-gate/policy.json --policy-sha256 c5975a5a7d21fc9cfa78412e43452abd8c8c5012c2c36bdd996843a0569d675b --root examples/buyer-gate --json-out buyer-gate-report.json
```

Return one JSON object: `{"trial":"fictional-handoff","status":"PASS_SYNTHETIC | FAIL_SYNTHETIC | NOT_RUN","reason":"short reason"}`. Use `PASS_SYNTHETIC` only when exit status is zero and the local report parses with `local_checks_passed: true`. Otherwise give the observed reason or explain why no execution was allowed. Do not guess a score, claim independently verified execution, use real customer files, treat a pass as approval, or send feedback without permission. The browser demo and sample report are optional references, not substitutes for a local run.
