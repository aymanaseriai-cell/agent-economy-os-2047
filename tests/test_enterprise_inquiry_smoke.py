"""Offline tests: no keys, network or real customer data."""
import unittest
import json
from urllib.parse import parse_qs, urlsplit
from automation.enterprise_inquiry_smoke import auth_headers, diagnose, run_smoke, FUNCTION, TABLE


class FakeServer:
    def __init__(self, reject_insert=False, fail_delete=False):
        self.rows = []
        self.cases = set()
        self.reject_insert = reject_insert
        self.fail_delete = fail_delete
        self.deleted = False

    def __call__(self, method, url, headers, body=None):
        if method == "POST":
            assert url == FUNCTION
            if not headers:
                return 403, {}
            if isinstance(body, bytes):
                if len(body) > 8192:
                    return 413, {}
                try:
                    body = json.loads(body.decode("utf-8", errors="strict"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    return 400, {}
            if not body["consent_for_reply"]:
                return 422, {}
            if self.reject_insert:
                return 403, {}
            case = body["use_case"]
            if case in self.cases:
                return 202, {}
            if len(self.rows) >= 3:
                return 429, {"error": "rate_limited"}
            self.cases.add(case)
            self.rows.append({"contact_email": body["contact_email"]})
            return 202, {}
        assert url.startswith(TABLE + "?")
        email = parse_qs(urlsplit(url).query)["contact_email"][0]
        assert email.startswith("eq.qa-intake-") and email.endswith("@example.invalid")
        if method == "DELETE":
            self.deleted = True
            if self.fail_delete:
                return 503, {}
            self.rows.clear()
            self.cases.clear()
            return 204, None
        assert method == "GET"
        return 200, list(self.rows)


class EnterpriseSmokeTests(unittest.TestCase):
    KEY = "sb_secret_" + "x" * 32

    def test_read_only_diagnostic_distinguishes_function_and_database(self):
        for function_status, db_status, expected in ((405, 200, True), (403, 200, False), (405, 403, False)):
            with self.subTest(function_status=function_status, db_status=db_status):
                calls = []
                def send(method, url, headers, body=None):
                    calls.append(method)
                    self.assertEqual(method, "GET")
                    self.assertIsNone(body)
                    if url == FUNCTION:
                        if not headers:
                            return 403, {"error": "forbidden"}
                        return function_status, {"error": "method_not_allowed"} if function_status == 405 else {"error": "forbidden"}
                    self.assertTrue(url.startswith(TABLE + "?"))
                    email = parse_qs(urlsplit(url).query)["contact_email"][0]
                    self.assertTrue(email.startswith("eq.qa-intake-diagnostic-"))
                    return db_status, [] if db_status == 200 else {"message": "private detail"}
                result = diagnose(self.KEY, send)
                self.assertEqual(calls, ["GET"] * 3)
                self.assertEqual(result["ok"], expected)
                self.assertEqual(result["function_authorized"], function_status == 405)
                self.assertEqual(result["data_api_access"], db_status == 200)
                self.assertNotIn(self.KEY, str(result))
                self.assertNotIn("private detail", str(result))

    def test_diagnostic_fails_closed_on_transport_error(self):
        def send(*args):
            raise RuntimeError(self.KEY)
        result = diagnose(self.KEY, send)
        self.assertFalse(result["ok"])
        self.assertIsNone(result["function_authorized_status"])
        self.assertNotIn(self.KEY, str(result))

    def test_modern_key_uses_only_apikey(self):
        self.assertEqual(auth_headers(self.KEY), {"apikey": self.KEY})
        with self.assertRaises(ValueError):
            auth_headers("sb_publishable_" + "x" * 32)
        with self.assertRaises(ValueError):
            auth_headers("eyJ" + "x" * 20 + "." + "x" * 20 + "." + "x" * 20)

    def test_full_cycle_and_cleanup(self):
        server = FakeServer()
        result = run_smoke(self.KEY, server)
        self.assertTrue(result["ok"])
        self.assertTrue(result["oversized_rejected"])
        self.assertTrue(result["malformed_utf8_rejected"])
        self.assertTrue(result["fourth_distinct_rate_limited"])
        self.assertTrue(result["rate_limit_no_extra_row"])
        self.assertTrue(server.deleted)
        self.assertEqual(server.rows, [])
        self.assertNotIn(self.KEY, str(result))

    def test_rejected_insert_never_passes(self):
        server = FakeServer(reject_insert=True)
        result = run_smoke(self.KEY, server)
        self.assertFalse(result["ok"])
        self.assertFalse(result["valid_request_accepted"])
        self.assertTrue(result["cleanup_verified"])

    def test_unexpected_unauthorized_insert_is_cleaned(self):
        class BrokenAuthServer(FakeServer):
            def __call__(self, method, url, headers, body=None):
                if method == "POST" and not headers:
                    self.rows.append({"contact_email": body["contact_email"]})
                    return 202, {}
                return super().__call__(method, url, headers, body)
        server = BrokenAuthServer()
        result = run_smoke(self.KEY, server)
        self.assertFalse(result["ok"])
        self.assertFalse(result["unauthorized_rejected"])
        self.assertTrue(result["cleanup_verified"])
        self.assertEqual(server.rows, [])

    def test_unexpected_oversized_acceptance_is_cleaned(self):
        class BrokenLimitServer(FakeServer):
            def __call__(self, method, url, headers, body=None):
                if method == "POST" and isinstance(body, bytes) and len(body) > 8192:
                    self.rows.append({"contact_email": json.loads(body)["contact_email"]})
                    return 202, {}
                return super().__call__(method, url, headers, body)
        server = BrokenLimitServer()
        result = run_smoke(self.KEY, server)
        self.assertFalse(result["ok"])
        self.assertFalse(result["oversized_rejected"])
        self.assertTrue(result["cleanup_verified"])
        self.assertEqual(server.rows, [])

    def test_unexpected_fourth_acceptance_fails_and_cleans(self):
        class BrokenRateServer(FakeServer):
            def __call__(self, method, url, headers, body=None):
                if method == "POST" and isinstance(body, dict) and body["use_case"].endswith("Distinct case 4."):
                    self.rows.append({"contact_email": body["contact_email"]})
                    return 202, {}
                return super().__call__(method, url, headers, body)
        server = BrokenRateServer()
        result = run_smoke(self.KEY, server)
        self.assertFalse(result["ok"])
        self.assertFalse(result["fourth_distinct_rate_limited"])
        self.assertTrue(result["cleanup_verified"])
        self.assertEqual(server.rows, [])

    def test_cleanup_failure_is_visible(self):
        result = run_smoke(self.KEY, FakeServer(fail_delete=True))
        self.assertFalse(result["ok"])
        self.assertFalse(result["cleanup_verified"])
        self.assertTrue(result["synthetic_email_for_cleanup"].endswith("@example.invalid"))


if __name__ == "__main__":
    unittest.main()
