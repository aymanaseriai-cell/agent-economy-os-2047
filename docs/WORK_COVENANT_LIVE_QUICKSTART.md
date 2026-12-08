# Five-minute Work Covenant API integration — review candidate

Python 3.10+; no credentials, private artifacts, payments or extra dependencies. This replaces the unavailable historical Supabase origin with the documented Cloudflare gateway. **Do not publish as a working integration until direct live acceptance succeeds.**

    python3 examples/work_covenant_live_quickstart.py
    python3 -m unittest discover -s tests -p 'test_work_covenant_live_quickstart.py' -v

The script first GETs /demo and verifies a pinned synthetic contract, then sends two fixed synthetic POST /v1/evaluate requests: correct bytes and a deliberately false status. Expected proof IDs are independently reproduced from the byte-matched deployed Cloudflare core (Git blob 454b9832dd1ec9456077d0dc6a815cca459cbe67). No returned user-controlled data is reflected into later requests. Unknown provider, redirects, inconsistent proof IDs, unexpected verdicts and unsupported economic claims fail closed. No fallback to a different URL, no credentials, no retries. Gateway attribution distinguishes legacy primary from local Cloudflare computation; neither implies restored primary or independent acceptance.

Endpoint: https://agent-economy-wc-failover.agent-economy-os2047.workers.dev

Local tests do not establish live availability or customer adoption. Current runner previously received 403 and independent DOTS read-only smokes succeeded; positive/negative live execution remains required. Do not bypass access controls. No production API change or commercial commitment. #98 stays open.
