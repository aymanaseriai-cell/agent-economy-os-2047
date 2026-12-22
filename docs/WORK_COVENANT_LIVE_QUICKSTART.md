# Five-minute Work Covenant API integration — review candidate

Python 3.10+; no credentials, private artifacts, payments or extra dependencies. This replaces the unavailable historical Supabase origin with the documented Cloudflare gateway. **Do not publish as a working integration until direct live acceptance succeeds.**

    python3 examples/work_covenant_live_quickstart.py
    python3 -m unittest discover -s tests -p 'test_work_covenant_live_quickstart.py' -v

The script first GETs /demo and verifies a pinned synthetic contract, then sends two fixed synthetic POST /v1/evaluate requests: correct bytes and a deliberately false status. Expected proof IDs are independently reproduced from the byte-matched deployed Cloudflare core (Git blob 454b9832dd1ec9456077d0dc6a815cca459cbe67). No returned user-controlled data is reflected into later requests. Unknown provider, redirects, inconsistent proof IDs, unexpected verdicts and unsupported economic claims fail closed. No fallback to a different URL, no credentials, no retries. Gateway attribution distinguishes legacy primary from local Cloudflare computation; neither implies restored primary or independent acceptance.

Endpoint: https://agent-economy-wc-failover.agent-economy-os2047.workers.dev

## Expected result and acceptance status

A successful stock run prints a JSON object with schema `agent-economy.live-api-smoke/1`, positive `local_checks_passed`, tampered_negative `local_checks_failed`, three recognized provider attributions, and both customer_adoption_verified and payment_verified false. A failed run exits nonzero and prints `LIVE_SMOKE_FAIL_CLOSED` with an error class. Treat failure as a stop, not as a successful integration. No alternate endpoint, credential, proxy override or access-control bypass is part of this guide.

| Evidence scope | Status as of 9 December 2026 |
| --- | --- |
| Offline regression suite at code head `5a7423cc60fef2cfbba8c77e3acdb8fbc96c1c08` | [PR CI 48137100730](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/runs/48137100730): 819 tests OK; offline enterprise API job passed. |
| Documented public gateway, synthetic demo and positive/negative evaluations | [PR #107 evidence](https://github.com/aymanaseriai-cell/agent-economy-os-2047/pull/107): on 8 December the exact check() assertions passed with an injected bounded HTTPS client on standard cloud egress, all three responses HTTP 200, attributed to supabase-primary. |
| Unmodified stock script's direct, no-proxy transport on a clean external machine | Not verified. Previous runner failed closed on HTTP/DNS reachability. The injected-client run does not establish stock transport success. |
| Published reproducible integration, independent customer use, production acceptance and settlement | Not established. |

Before release, obtain an authorized clean-environment run of the unmodified command and record the exact source revision, date, exit status, provider attribution and positive/negative results without credentials or private artifacts. Review the release candidate against [gate #98](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/98). Do not publish this guide as an accepted live integration until the applicable gate is satisfied. No production API change, payment, or commercial commitment.
