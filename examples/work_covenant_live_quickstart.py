#!/usr/bin/env python3
"""Review candidate: fixed synthetic public gateway verification, no credentials."""
import copy
import json
import sys
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler

BASE = "https://agent-economy-wc-failover.agent-economy-os2047.workers.dev"
SCHEMA = "agent-economy.work-covenant.v1"
CONTRACT_ID = "c46af9bc5d911c5feec5f008735a4ec4cfe00d8695a55f66e05913318d5c705d"
CONTRACT = {"schema": SCHEMA, "scope": "caller_supplied_work_requirements_only",
    "task": {"title": "Generate reproducible JSON report", "id": "demo_public_qa"},
    "criteria": [
        {"id": "report_exists", "type": "artifact_exists", "artifact": "report.json"},
        {"id": "status_ok", "type": "json_pointer_equals", "artifact": "report.json", "pointer": "/ok", "expected": True},
        {"id": "report_test", "type": "test_summary", "suite": "unit", "min_passed": 3, "max_failed": 0}]}
SAMPLE = {"artifacts": [{"name": "report.json", "content": '{"ok":true}'}],
          "reported_tests": [{"suite": "unit", "passed": 3, "failed": 0}]}
PROOFS = ("fee775592100af7e2d1ddf0fdbf7573e22838355344d2f0a24e89a8bfa3d7e95",
          "305e97a0d615ce97b73c68229be05b78c2971b420322d73298996252a04145ec")
PROVIDERS = {"supabase-primary", "cloudflare-local-v4"}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError("Redirect refused")

def require(condition, error):
    if not condition:
        raise RuntimeError(error)

def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result

def reject_constant(_):
    raise ValueError("Non-standard JSON constant")

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)

def live_json(path, payload=None):
    require((path == "/demo" and payload is None) or
            (path == "/v1/evaluate" and payload is not None), "Unsupported request")
    data = None if payload is None else canonical(payload).encode()
    require(data is None or len(data) <= 16384, "Request too large")
    req = Request(BASE + path, data=data, method="GET" if data is None else "POST",
                  headers={"Content-Type": "application/json", "Accept": "application/json"})
    # No redirects, credential forwarding, proxy environment or retries.
    opener = build_opener(ProxyHandler({}), NoRedirect())
    with opener.open(req, timeout=12) as response:
        require(response.status == 200 and response.geturl() == BASE + path, "Unexpected response")
        require(response.headers.get_content_type() == "application/json", "Unexpected content type")
        provider = response.headers.get("x-agent-economy-upstream")
        require(provider in PROVIDERS, "Missing or unknown provider attribution")
        raw = response.read(32769)
    require(len(raw) <= 32768, "Response too large")
    result = json.loads(raw, object_pairs_hook=unique_pairs, parse_constant=reject_constant)
    require(isinstance(result, dict), "Unexpected JSON response")
    return result, provider

def check(client=live_json):
    demo, source = client("/demo")
    require(source in PROVIDERS, "Unknown provider attribution")
    require(demo.get("ok") is True and demo.get("schema") == SCHEMA
            and demo.get("status") == "compiled", "Invalid demo")
    require(demo.get("contract_id") == CONTRACT_ID
            and canonical(demo.get("contract")) == canonical(CONTRACT)
            and canonical(demo.get("sample_submission")) == canonical(SAMPLE), "Pinned demo drift")
    providers = [source]
    for index, expected in enumerate(("local_checks_passed", "local_checks_failed")):
        # Never reflect arbitrary provider-supplied fields into a subsequent request.
        payload = {"contract": copy.deepcopy(CONTRACT), "contract_id": CONTRACT_ID,
                   "submission": copy.deepcopy(SAMPLE)}
        if index:
            payload["submission"]["artifacts"][0]["content"] = '{"ok":false}'
        response, provider = client("/v1/evaluate", payload)
        require(provider in PROVIDERS, "Unknown provider attribution")
        providers.append(provider)
        require(response.get("schema") == SCHEMA and response.get("ok") is True, "Invalid evaluation")
        require(response.get("status") == expected, "Unexpected evaluation outcome")
        require(response.get("contract_id") == CONTRACT_ID and response.get("proof_id") == PROOFS[index],
                "Pinned proof drift")
        checks = response.get("results")
        require(isinstance(checks, list) and len(checks) == 3
                and all(isinstance(item, dict) for item in checks), "Unexpected criteria")
        require([(x.get("id"), x.get("pass") is True, x.get("pass") is False) for x in checks]
                == [("report_exists", True, False), ("status_ok", not index, bool(index)),
                    ("report_test", True, False)], "Unexpected criterion outcome")
        require(response.get("evidence_covers_supplied_bytes_only") is True
                and response.get("has_unverified_self_reports") is True,
                "Unexpected evidence scope")
        require([(x.get("type"), x.get("evidence_basis")) for x in checks] ==
                [("artifact_exists", "supplied_bytes"),
                 ("json_pointer_equals", "supplied_bytes"),
                 ("test_summary", "unverified_self_report")],
                "Unexpected evidence basis")
        for key in ("buyer_acceptance_verified", "payment_verified", "onchain_settlement_verified"):
            require(response.get(key) is False, "Unsupported " + key)
    return {"schema": "agent-economy.live-api-smoke/1", "public_endpoint": BASE,
            "positive": "local_checks_passed", "tampered_negative": "local_checks_failed",
            "providers": providers, "customer_adoption_verified": False, "payment_verified": False}

if __name__ == "__main__":
    try:
        print(json.dumps(check(), indent=2, sort_keys=True))
    except (ValueError, TypeError, KeyError, RuntimeError, OSError, TimeoutError) as exc:
        print("LIVE_SMOKE_FAIL_CLOSED: " + type(exc).__name__, file=sys.stderr)
        sys.exit(1)
