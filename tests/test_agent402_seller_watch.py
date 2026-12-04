import base64
import json
import unittest
from unittest.mock import patch
from automation.agent402_seller_watch import (
    CHAIN, USDC, QUERY, ROUTES, check_index, check_quote, find_rank, inspect, micro_usdc_price
)

TEST_PAYEE = "0x" + "12" * 20
TEST_REF = "abcdefghijklmnopqrst"

def header(payee=TEST_PAYEE, amount="5000", network=CHAIN, asset=USDC):
    quote = {"x402Version": 2, "accepts": [{
        "scheme": "exact", "network": network, "asset": asset,
        "payTo": payee, "amount": amount
    }]}
    return {"payment-required": base64.urlsafe_b64encode(json.dumps(quote).encode()).decode().rstrip("=")}

def sample_tool():
    return {"method": "GET", "route": "/api/v1/receipt", "price": 0.005,
            "executeViaCallableNow": True, "executeViaLane": "unproven",
            "routerDispatchByChain": {"base": {"unprovenTier": True, "unprovenMaxUsd": 0.05}}}

def sample_index(origin):
    return {"origin": origin, "health": 1, "routable": True,
            "routerDispatchEligible": False, "routerDispatchReason": "settlement_required",
            "tools": [sample_tool()]}

class SellerWatchTests(unittest.TestCase):
    def test_monitor_without_approved_payee_does_not_probe(self):
        for candidate in (None, "", "0x" + "0" * 40, "not-an-address"):
            with self.subTest(candidate=candidate):
                with patch("automation.agent402_seller_watch.http") as http:
                    report = inspect(candidate)
                http.assert_not_called()
                self.assertFalse(report["all_ready"])
                self.assertFalse(report["payment_release_authorized"])
                self.assertFalse(report["independent_receiving_wallet_supplied"])
                self.assertEqual(report["blocked_reason"], "missing_or_invalid_independent_payee")
                self.assertEqual(report["buyer_purchases_performed"], 0)

    def test_monitor_rejects_old_quote_even_when_index_is_ready(self):
        approved = "0x" + "aB" * 20
        def fixture_http(url, payload=None):
            if "/api/index?" in url or url.endswith("/api/route"):
                return 200, {}, "{}"
            return 402, header(), ""
        with patch("automation.agent402_seller_watch.http", side_effect=fixture_http):
            with patch("automation.agent402_seller_watch.check_index", return_value={"ok": True}):
                report = inspect(approved, TEST_REF)
        self.assertTrue(report["independent_receiving_wallet_supplied"])
        self.assertFalse(report["all_ready"])
        self.assertFalse(report["independent_receiving_wallet_quotes_match"])
        self.assertFalse(report["payment_release_authorized"])

    def test_missing_payee_argument_fails_closed(self):
        self.assertEqual(check_quote(402, header(), 5000)["reason"], "invalid_expected_payee")

    def test_invalid_project_ref_never_probes(self):
        for ref in (None, "", "bad", "A" * 20, "a" * 19, "a" * 21, "a" * 19 + "/"):
            with self.subTest(ref=ref), patch("automation.agent402_seller_watch.http") as http:
                report = inspect(TEST_PAYEE, ref)
                http.assert_not_called()
                self.assertFalse(report["all_ready"])
                self.assertFalse(report["payment_release_authorized"])
                self.assertEqual(report["blocked_reason"], "missing_or_invalid_independent_project_ref")

    def test_explicit_origin_used_for_all_quotes(self):
        import urllib.parse
        base = f"https://{TEST_REF}.supabase.co/functions/v1"
        def response(url, body=None):
            if url.endswith("/api/route"):
                return 200, {}, "{}"
            if "/api/index?" in url:
                origin = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["seller"][0]
                self.assertTrue(origin.startswith(base + "/"))
                return 200, {}, "{}"
            self.assertTrue(url.startswith(base + "/"))
            return 402, header(amount="10000" if "/agent-usdc-receipt/" in url else "5000"), ""
        with patch("automation.agent402_seller_watch.http", side_effect=response) as http:
            with patch("automation.agent402_seller_watch.check_index", return_value={"ok": True}):
                report = inspect(TEST_PAYEE, TEST_REF)
        self.assertEqual(http.call_count, 8)
        self.assertTrue(report["all_ready"])
        self.assertFalse(report["payment_release_authorized"])

    def test_challenge_true_and_no_payment(self):
        v = check_quote(402, header(), 5000, TEST_PAYEE)
        self.assertTrue(v["ok"])
        self.assertFalse(v["payment_submitted"])

    def test_bad_payee_rejected(self):
        self.assertFalse(check_quote(402, header(payee="0x" + "0" * 40), 5000, TEST_PAYEE)["ok"])

    def test_independently_pinned_payee_overrides_legacy_expectation(self):
        approved = "0x" + "aB" * 20
        self.assertFalse(check_quote(402, header(), 5000, approved)["ok"])
        self.assertTrue(check_quote(402, header(payee=approved.lower()), 5000, approved)["ok"])

    def test_invalid_independent_payee_fails_closed(self):
        for invalid in (None, "", "0x1234", "0x" + "0" * 40, "0x" + "z" * 40):
            self.assertFalse(check_quote(402, header(), 5000, invalid)["ok"])

    def test_non_object_quote_fails_closed(self):
        for value in (None, [], "not an object"):
            encoded = base64.urlsafe_b64encode(json.dumps(value).encode()).decode()
            self.assertFalse(check_quote(402, {"payment-required": encoded}, 5000, TEST_PAYEE)["ok"])

    def test_wrong_price_rejected(self):
        self.assertFalse(check_quote(402, header(amount="9000"), 5000, TEST_PAYEE)["ok"])

    def test_wrong_chain_and_token_rejected(self):
        self.assertFalse(check_quote(402, header(network="eip155:1"), 5000, TEST_PAYEE)["ok"])
        self.assertFalse(check_quote(402, header(asset="0x" + "0" * 40), 5000, TEST_PAYEE)["ok"])

    def test_missing_quote_rejected(self):
        self.assertFalse(check_quote(200, {}, 5000, TEST_PAYEE)["ok"])
        self.assertFalse(check_quote(402, {"payment-required": "garbage"}, 5000, TEST_PAYEE)["ok"])

    def test_tool_unproven_is_callable_even_when_origin_flag_false(self):
        origin = "https://example.supabase.co/receipt"
        v = check_index(sample_index(origin), origin, 5000)
        self.assertTrue(v["ok"])
        self.assertFalse(v["origin_level_dispatch_eligible"])
        self.assertEqual(v["tool_level_execute_lane"], "unproven")

    def test_tool_not_callable_rejected(self):
        origin = "https://example.supabase.co/receipt"
        index = sample_index(origin)
        index["tools"][0]["executeViaCallableNow"] = False
        self.assertFalse(check_index(index, origin, 5000)["ok"])

    def test_wrong_origin_rejected(self):
        self.assertFalse(check_index(sample_index("https://bad.example"), "https://trusted.example", 5000)["ok"])

    def test_bountytruth_marketplace_route_uses_expected_path(self):
        route = "/api/v1/audit"
        origin = "https://example.supabase.co/functions/v1/agent-bounty-truth-gate"
        index = sample_index(origin)
        index["tools"][0]["route"] = route
        self.assertTrue(check_index(index, origin, 5000, route)["ok"])
        self.assertFalse(check_index(index, origin, 5000, "/api/v1/receipt")["ok"])

    def test_string_display_price_accepts_exact_micro_usdc(self):
        origin = "https://example.supabase.co/agent-bounty-truth-gate"
        index = sample_index(origin)
        index["tools"][0]["route"] = "/api/v1/audit"
        index["tools"][0]["price"] = "$0.005"
        self.assertTrue(check_index(index, origin, 5000, "/api/v1/audit")["ok"])
        self.assertEqual(micro_usdc_price("$0.005"), 5000)
        self.assertEqual(micro_usdc_price(0.005), 5000)

    def test_invalid_or_wrong_currency_price_is_not_accepted(self):
        for raw in (None, True, "0.005 USD", "USDC 0.005", "-0.005", "0.0000009", "$0.006"):
            self.assertNotEqual(micro_usdc_price(raw), 5000)

    def test_bountytruth_route_is_in_monitoring_roster(self):
        self.assertIn(("agent-bounty-truth-gate", 5000, "/api/v1/audit"), ROUTES)

    def test_bountytruth_discovery_rank(self):
        x = {"results": [{"seller": "https://example.test/bounty", "route": "/api/v1/audit"}]}
        self.assertEqual(find_rank(x, "https://example.test/bounty", "/api/v1/audit"), 1)

    def test_ranking_not_interpreted_as_payment(self):
        a = "https://example.supabase.co/receipt"
        self.assertEqual(find_rank({"results": [{"seller": a, "route": "/api/v1/receipt"}]}, a), 1)
        self.assertIsNone(find_rank({"results": []}, a))

if __name__ == "__main__":
    unittest.main()
