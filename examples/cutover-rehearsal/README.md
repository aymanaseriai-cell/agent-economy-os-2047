# Buyer Gate — cutover evaluation (review candidate)

**Status:** free, synthetic, review-only. Not an approved production release, independent audit, paid offer, or assurance that a cutover is safe.

## Question for a migration partner

Before retiring a previous automation, does a buyer-controlled evidence check detect a material discrepancy that your existing sign-off procedure misses, or save enough repeat review time to justify integration? If neither is true, do not adopt this approach.

## Reproduce the fixed example

Use a trusted checkout of the exact reviewed candidate on a POSIX system with Python 3.12 or later. Inspect the source before running it. No package install, API key, account, network access, upload, or customer data is needed after obtaining the checkout.

```sh
python3 -I examples/cutover-rehearsal/run.py
```

The script generates nine synthetic cases in a temporary directory, pins a buyer-defined policy before evaluation, runs the local checker, validates results, and prints a JSON summary. Only the matching case should pass. The scenario includes missing and duplicated events, incorrect output, version or environment, missing rollback rehearsal, and hidden extra events despite a matching declared count.

The full-file hash is specific to the canonical synthetic fixture. It deliberately rejects alternate serialization; it is not general-purpose semantic reconciliation. All results concern submitted bytes, not independent execution or real rollback capability.

## Prepare a blinded partner packet

From the reviewed checkout, run `python3 -I examples/cutover-rehearsal/blind_packet.py ./new-evaluation` in a trusted local directory. The destination must not exist. Share only `new-evaluation/partner-packet`, which contains shuffled, neutrally numbered synthetic cases, fixed criteria and a blank decision sheet. Retain `facilitator-only` locally: it contains the answer key, evidence hashes and pinned policy. Do not share the full repository or rehearsal output before the partner records decisions if you want the comparison to be blinded. This is procedural blinding, not secrecy: the synthetic fixtures and generator are public. Record actual preparation and review time separately; no automated collection or uploads occur.

## Run a fair partner comparison

1. Agree on the intended decision and acceptance criteria before either method sees the producer's evidence. Use only fictional data.
2. Have the partner apply their normal checklist to the same nine cases without seeing expected verdicts. Record decisions and active review time. The built-in count-only comparison is a toy control, not a substitute for the partner's actual method.
3. Separately run Buyer Gate on identical fixture bytes; record setup time and per-case review time. Do not count policy preparation as free.
4. Reveal expected outcomes and compare false accepts and false rejects for each method. Note any real decision-relevant difference and explain whether the discrepancy can be verified from evidence or would require independent collection.
5. If there is value, repeat on a second distinct synthetic workflow. Use a separately pinned buyer policy. Do not publish customer information or ask for real data, access, or secrets.

### Generate the Buyer Gate decision sheet automatically

For the trusted, fictional packet only, retain the independently pinned policy digest before evaluating the cases. Supply that digest (not one obtained from the candidate evidence), and the actual measured setup time in whole seconds:

```sh
python3 -I examples/cutover-rehearsal/evaluate_packet.py ./new-evaluation/partner-packet ./new-evaluation/facilitator-only/policy.json --policy-sha256 YOUR_PIN --preparation-seconds YOUR_MEASURED_SECONDS > buyer-gate.json
```

Choose a fresh local output filename: shell redirection can overwrite an existing file. The evaluator invokes the local checker for each of the nine cases and measures elapsed evaluation time. It does not read the answer key. Setup time is supplied by the operator and must include preparation effort; it is not verified automatically. Use only the generated synthetic packet in a trusted local directory. This is a local prototype, not a hosted service or real cutover authorization.

### Score the complete decision sheets locally

Copy the blank decision sheet separately for each method. Record actual preparation and review seconds and nine Boolean decisions before revealing the answer key. Then the facilitator can run:

```sh
python3 -I examples/cutover-rehearsal/score_packet.py ./new-evaluation existing.json buyer-gate.json
```

The scorer verifies local fixture, policy and partner criteria digests, rejects incomplete or duplicate decisions, and compares false accepts, false rejects and total time including preparation. It reports a preliminary pilot signal only for fewer unsafe accepts without additional false rejects, or equal error counts with lower total time. Timings and decisions are self-reported, and the local answer key is trusted, not externally authenticated. Generate a fresh packet with this revision; older packets without the criteria digest are rejected. The answer key must remain trusted; these checks do not prove that a partner actually used the original criteria. No verified customer savings, revenue, production authorization or external collection is implied.

### Comparison record (blank; no measured customer results)

| Metric | Existing procedure | Buyer Gate |
| --- | --- | --- |
| Preparation minutes | Not measured | Not measured |
| Review minutes (all cases) | Not measured | Not measured |
| Unsafe fixture decisions accepted | Not measured | Not measured |
| Valid fixture decisions rejected | Not measured | Not measured |
| Can partner repeat without our help? | Not measured | Not measured |

A meaningful pilot outcome would be fewer unsafe accepts without introducing unjustified rejections, or lower total review effort at comparable accuracy. For a second independent workflow, assess whether setup effort falls and the partner can rerun the checks without our help. A synthetic result is only a reason to investigate further, not proof of savings or willingness to pay.

## Scope and stop conditions

No production cutover advice, certification, access to client systems, financial transaction, confidential evidence collection, or purchase request. Do not treat a local PASS as approval to disable a real workflow. The partner's authorized decision owner retains responsibility. If there is no incremental value, stop the experiment rather than adding features. Any commercial engagement needs separate scope agreement and applicable legal, security and payment clearance under the repository's commercial release gate.
