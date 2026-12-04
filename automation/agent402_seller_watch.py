#!/usr/bin/env python3
"""Read-only x402 seller-availability audit. No paid calls, wallet signing or outreach."""
import argparse
import base64
import datetime as dt
import json
import re
from decimal import Decimal, InvalidOperation
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

AGENT402 = "https://agent402.tools"
USDC = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"
CHAIN = "eip155:8453"
QUERY = "Verify a native USDC transfer on Base using 2 of 3 independent RPC providers with transaction hash"
BOUNTY_QUERY = "Check if a paid GitHub bounty issue has real USDC escrow, unsafe instructions or false payout claims"
ROUTES = (("agent-usdc-receipt-lite", 5000, "/api/v1/receipt"),
          ("agent-usdc-receipt", 10000, "/api/v1/receipt"),
          ("agent-bounty-truth-gate", 5000, "/api/v1/audit"))
LIMIT = 700000

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, url):
        return None

def http(url, body=None):
    """Only caller-constructed, publicly documented URLs are ever used."""
    headers = {"User-Agent": "AgentEconomy-SellerAudit/1.0", "Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers,
                                 method="POST" if body is not None else "GET")
    try:
        res = urllib.request.build_opener(NoRedirect).open(req, timeout=14)
    except urllib.error.HTTPError as exc:
        res = exc
    with res:
        data = res.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError("oversized_response")
        return res.status, {k.lower(): v for k, v in res.headers.items()}, data

def check_quote(status, headers, expected_amount, expected_payee=None):
    """Check the actual 402 challenge, never perform its requested payment."""
    if not isinstance(expected_payee, str) or not re.fullmatch(r"0x[0-9a-fA-F]{40}", expected_payee) or int(expected_payee, 16) == 0:
        return {"ok": False, "reason": "invalid_expected_payee", "http": status}
    if status != 402 or "payment-required" not in headers:
        return {"ok": False, "reason": "missing_payment_challenge", "http": status}
    encoded = headers["payment-required"]
    if not isinstance(encoded, str) or not 32 <= len(encoded) <= 12000:
        return {"ok": False, "reason": "bad_challenge_size", "http": status}
    try:
        challenge = json.loads(base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)))
    except (ValueError, TypeError):
        return {"ok": False, "reason": "invalid_challenge", "http": status}
    if not isinstance(challenge, dict):
        return {"ok": False, "reason": "invalid_challenge", "http": status}
    accepts = challenge.get("accepts", [])
    if challenge.get("x402Version") != 2 or not isinstance(accepts, list) or len(accepts) != 1:
        return {"ok": False, "reason": "invalid_x402_terms", "http": status}
    data = accepts[0]
    if not isinstance(data, dict):
        return {"ok": False, "reason": "invalid_accept", "http": status}
    assertions = {
        "network": data.get("network") == CHAIN,
        "asset": str(data.get("asset", "")).lower() == USDC.lower(),
        "payee": str(data.get("payTo", "")).lower() == expected_payee.lower(),
        "amount": str(data.get("amount")) == str(expected_amount),
        "scheme": data.get("scheme") == "exact",
    }
    return {"ok": all(assertions.values()), "checks": assertions, "http": status,
            "price_usdc": expected_amount / 1_000_000, "payment_submitted": False}

def micro_usdc_price(value):
    """Parse a provider's numeric or $-prefixed display price exactly.

    Do not interpret unexpected currencies, malformed strings or booleans.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    raw = str(value).removeprefix("$")
    if not re.fullmatch(r"(?:0|[1-9][0-9]{0,7})(?:\.[0-9]{1,6})?", raw):
        return None
    try:
        amount = Decimal(raw) * Decimal(1000000)
        if amount != amount.to_integral_value():
            return None
        return int(amount)
    except (InvalidOperation, ValueError):
        return None

def check_index(index, origin, amount, route="/api/v1/receipt"):
    if not isinstance(index, dict) or index.get("origin") != origin:
        return {"ok": False, "reason": "index_origin_mismatch"}
    tools = index.get("tools", [])
    if not isinstance(tools, list):
        return {"ok": False, "reason": "invalid_tools"}
    rows = [x for x in tools if isinstance(x, dict)
            and x.get("method") == "GET" and x.get("route") == route
            and micro_usdc_price(x.get("price")) == amount]
    if len(rows) != 1:
        return {"ok": False, "reason": "missing_or_duplicate_paid_tool"}
    tool = rows[0]
    layer = (tool.get("routerDispatchByChain") or {}).get("base") or {}
    checks = {
        "healthy": index.get("health") == 1,
        "routable": index.get("routable") is True,
        "callable_now": tool.get("executeViaCallableNow") is True,
        "unproven_lane": tool.get("executeViaLane") == "unproven",
        "unproven_tier": layer.get("unprovenTier") is True,
    }
    return {"ok": all(checks.values()), "checks": checks,
            "origin_level_dispatch_eligible": index.get("routerDispatchEligible"),
            "origin_dispatch_reason": index.get("routerDispatchReason"),
            "tool_level_execute_lane": tool.get("executeViaLane"),
            "unproven_max_usd": layer.get("unprovenMaxUsd"),
            "request_runtime_verified": ((tool.get("requestContract") or {}).get("runtimeVerified") is True)}

def find_rank(route_result, origin, route="/api/v1/receipt"):
    rows = route_result.get("results", []) if isinstance(route_result, dict) else []
    if not isinstance(rows, list):
        return None
    return next((i for i, x in enumerate(rows, 1)
                 if isinstance(x, dict) and x.get("seller") == origin
                 and x.get("route") == route), None)

def inspect(expected_payee=None, expected_project_ref=None):
    report = {"schema": "agent-economy.agent402-seller-watch.v1",
              "observed_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
              "mode": "read_only", "buyer_purchases_performed": 0,
              "sales_verified": False,
              "independent_receiving_wallet_supplied": expected_payee is not None,
              "payment_release_authorized": False,
              "sales_verification_scope": "NOT_CHECKED",
              "notes": "Tool callable via unproven lane may coexist with origin-level settlement_required. A ready tool is not a sale.",
              "routes": []}
    if not isinstance(expected_payee, str) or not re.fullmatch(r"0x[0-9a-fA-F]{40}", expected_payee) or int(expected_payee, 16) == 0:
        report["independent_receiving_wallet_supplied"] = False
        report["independent_receiving_wallet_quotes_match"] = None
        report["all_ready"] = False
        report["blocked_reason"] = "missing_or_invalid_independent_payee"
        return report
    if not isinstance(expected_project_ref, str) or not re.fullmatch(r"[a-z]{20}", expected_project_ref):
        report["independent_receiving_wallet_quotes_match"] = None
        report["all_ready"] = False
        report["blocked_reason"] = "missing_or_invalid_independent_project_ref"
        return report
    origin_base = f"https://{expected_project_ref}.supabase.co/functions/v1"
    for slug, amount, route in ROUTES:
        origin = origin_base + "/" + slug
        row = {"slug": slug, "route": route, "origin": origin, "expected_price_usdc": amount / 1_000_000}
        try:
            indexed_url = AGENT402 + "/api/index?" + urllib.parse.urlencode({"seller": origin})
            status, _, body = http(indexed_url)
            if status != 200:
                raise ValueError("index_not_200")
            row["index"] = check_index(json.loads(body), origin, amount, route)
            quote_url = origin + (route + "?tx=0x" + "0" * 64 if route == "/api/v1/receipt" else route)
            status, headers, _ = http(quote_url)
            row["quote"] = check_quote(status, headers, amount, expected_payee)
        except (OSError, ValueError, urllib.error.URLError, UnicodeError) as exc:
            row["probe_error_type"] = type(exc).__name__
        row["ready_for_unproven_route"] = (
            row.get("index", {}).get("ok") is True
            and row.get("quote", {}).get("ok") is True
        )
        report["routes"].append(row)
    try:
        status, _, raw = http(AGENT402 + "/api/route", json.dumps({"query": QUERY}).encode())
        if status != 200:
            raise ValueError("route_not_200")
        routed = json.loads(raw)
        report["free_router_discovery"] = {
            "query": QUERY, "http": status,
            "ranks_among_returned": {
                row["slug"]: find_rank(routed, row["origin"], row["route"]) for row in report["routes"]
            },
            "result_count": routed.get("count"),
            "payment_executed": False,
        }
    except (OSError, ValueError, urllib.error.URLError, UnicodeError) as exc:
        report["router_error_type"] = type(exc).__name__
    try:
        status, _, raw = http(AGENT402 + "/api/route", json.dumps({"query": BOUNTY_QUERY, "top": 25}).encode())
        if status != 200:
            raise ValueError("bounty_route_not_200")
        routed = json.loads(raw)
        bounty_origin = origin_base + "/agent-bounty-truth-gate"
        report["bounty_router_discovery"] = {
            "query": BOUNTY_QUERY,
            "rank_among_returned": find_rank(routed, bounty_origin, "/api/v1/audit"),
            "returned": routed.get("returned"),
            "payment_executed": False,
        }
    except (OSError, ValueError, urllib.error.URLError, UnicodeError) as exc:
        report["bounty_router_error_type"] = type(exc).__name__
    report["all_ready"] = all(row["ready_for_unproven_route"] for row in report["routes"])
    report["independent_receiving_wallet_quotes_match"] = (
        all(row.get("quote", {}).get("checks", {}).get("payee") is True for row in report["routes"])
        if expected_payee is not None else None
    )
    return report

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="agent402-seller-status.json")
    parser.add_argument("--expected-payee", help="Independently approved receiving address; no private key or signing")
    parser.add_argument("--expected-project-ref", help="Independently verified public Supabase project reference")
    args = parser.parse_args()
    if args.expected_payee is not None and (not re.fullmatch(r"0x[0-9a-fA-F]{40}", args.expected_payee) or int(args.expected_payee, 16) == 0):
        parser.error("expected payee must be a nonzero 20-byte hexadecimal address")
    report = inspect(args.expected_payee, args.expected_project_ref)
    Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ready": report["all_ready"], "ranks": report.get("free_router_discovery", {}).get("ranks_among_returned"),
                      "report": args.output}))
    return 0 if report["all_ready"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
