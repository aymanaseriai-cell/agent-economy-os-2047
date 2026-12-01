"""Explicit opt-in, staging-only synthetic HTTP smoke test. Never log secrets."""
import argparse
import getpass
import json
import os
import re
import uuid
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

ORIGIN = "https://slxcsawutbyetqvqzmnc.supabase.co"
FUNCTION = ORIGIN + "/functions/v1/enterprise-inquiry-preview"
TABLE = ORIGIN + "/rest/v1/enterprise_inquiries"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def auth_headers(key):
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{20,4096}", key):
        raise ValueError("invalid server credential format")
    if key.startswith("sb_secret_"):
        return {"apikey": key}
    raise ValueError("modern default server secret required")


def request(method, url, headers, body=None):
    if url != FUNCTION and not url.startswith(TABLE + "?"):
        raise ValueError("unexpected endpoint")
    hdr = {"Accept": "application/json", **headers}
    data = body if isinstance(body, bytes) else None if body is None else json.dumps(body).encode("utf-8")
    if data is not None:
        hdr["Content-Type"] = "application/json"
    req = Request(url, data=data, headers=hdr, method=method)
    opener = build_opener(ProxyHandler({}), NoRedirect())
    try:
        response = opener.open(req, timeout=15)
    except HTTPError as exc:
        response = exc
    with response:
        raw = response.read(65537)
        if len(raw) > 65536:
            raise ValueError("response too large")
        return response.status, json.loads(raw) if raw else None


def diagnose(key, send=request):
    """Read-only probes separate function authorization from Data API access."""
    headers = auth_headers(key)
    email = "qa-intake-diagnostic-" + uuid.uuid4().hex + "@example.invalid"
    query = TABLE + "?" + urlencode({"contact_email": "eq." + email,
                                     "select": "contact_email"})
    result = {"mode": "read_only", "function_anonymous_status": None,
              "function_authorized_status": None, "data_api_status": None,
              "anonymous_rejected": False, "function_authorized": False,
              "data_api_access": False}
    for name, url, hdr in (
        ("function_anonymous", FUNCTION, {}),
        ("function_authorized", FUNCTION, headers),
        ("data_api", query, headers),
    ):
        try:
            status, body = send("GET", url, hdr)
            result[name + "_status"] = status
            if name == "function_anonymous":
                result["anonymous_rejected"] = status in (401, 403)
            elif name == "function_authorized":
                result["function_authorized"] = status == 405 and body == {"error": "method_not_allowed"}
            else:
                result["data_api_access"] = status == 200 and body == []
        except Exception:
            # Never expose request headers, response body, or exception text.
            continue
    result["ok"] = all(result[name] for name in
                       ("anonymous_rejected", "function_authorized", "data_api_access"))
    return result


def run_smoke(key, send=request):
    headers = auth_headers(key)
    email = "qa-intake-" + uuid.uuid4().hex + "@example.invalid"
    query = TABLE + "?" + urlencode({"contact_email": "eq." + email,
                                     "select": "contact_email"})
    row = {"organization": "Synthetic QA only", "contact_email": email,
           "buyer_type": "other", "agent_volume_band": "exploring",
           "use_case": "Synthetic staging HTTP verification, not a customer inquiry.",
           "consent_for_reply": True}
    results = {}
    attempted_insert = False

    def count_rows():
        status, data = send("GET", query, headers)
        if status != 200 or not isinstance(data, list) or any(
                not isinstance(x, dict) or x.get("contact_email") != email for x in data):
            raise ValueError("targeted row verification failed")
        return len(data)

    def expect(name, actual, expected):
        results[name] = actual == expected
        if not results[name]:
            raise ValueError("check failed")

    try:
        expect("initial_empty", count_rows(), 0)
        # Even unexpectedly accepted negative probes must be cleaned up.
        attempted_insert = True
        expect("unauthorized_rejected", send("POST", FUNCTION, {}, row)[0], 403)
        expect("consent_required", send("POST", FUNCTION, headers,
                                        {**row, "consent_for_reply": False})[0], 422)
        encoded = json.dumps(row).encode("utf-8")
        oversized = encoded + b" " * (8193 - len(encoded))
        expect("oversized_rejected", send("POST", FUNCTION, headers, oversized)[0], 413)
        malformed = encoded.replace(b"Synthetic QA only", b"Synthetic QA \xff only", 1)
        expect("malformed_utf8_rejected", send("POST", FUNCTION, headers, malformed)[0], 400)
        expect("invalid_requests_no_rows", count_rows(), 0)
        expect("valid_request_accepted", send("POST", FUNCTION, headers, row)[0], 202)
        expect("one_stored_row", count_rows(), 1)
        expect("replay_accepted", send("POST", FUNCTION, headers, row)[0], 202)
        expect("replay_no_duplicate", count_rows(), 1)
        for i in (2, 3):
            distinct = {**row, "use_case": row["use_case"] + f" Distinct case {i}."}
            expect(f"distinct_{i}_accepted", send("POST", FUNCTION, headers, distinct)[0], 202)
            expect(f"distinct_{i}_stored", count_rows(), i)
        fourth = {**row, "use_case": row["use_case"] + " Distinct case 4."}
        status, data = send("POST", FUNCTION, headers, fourth)
        expect("fourth_distinct_rate_limited", status, 429)
        expect("rate_limit_response", data, {"error": "rate_limited"})
        expect("rate_limit_no_extra_row", count_rows(), 3)
    except Exception:
        results["completed"] = False
    else:
        results["completed"] = True
    finally:
        if attempted_insert:
            try:
                status, _ = send("DELETE", query, {**headers, "Prefer": "return=minimal"})
                results["cleanup_verified"] = status in (200, 204) and count_rows() == 0
            except Exception:
                results["cleanup_verified"] = False
        else:
            results["cleanup_verified"] = None
    if results["cleanup_verified"] is False:
        results["synthetic_email_for_cleanup"] = email
    results["ok"] = results["completed"] and results["cleanup_verified"] is True
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--run-staging", action="store_true",
                      help="authorize synthetic insert/replay and exact-row cleanup")
    mode.add_argument("--diagnose-staging", action="store_true",
                      help="read-only authentication and Data API probes")
    args = parser.parse_args()
    key = os.environ.get("AE_STAGING_SECRET_KEY")
    if not key:
        key = getpass.getpass("Staging server secret (hidden): ")
    try:
        result = diagnose(key) if args.diagnose_staging else run_smoke(key)
    except Exception:
        print(json.dumps({"ok": False, "error": "credential_or_setup_failed"}))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
