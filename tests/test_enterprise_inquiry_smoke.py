"""Offline tests: no keys, network or real customer data."""
import unittest
import json
from urllib.parse import parse_qs, urlsplit
from automation.enterprise_inquiry_smoke import auth_headers, run_smoke, FUNCTION, TABLE


class FakeServer:
    def __init__(self, reject_insert=False, fail_delete=False):
        self.rows = []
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
            if not self.rows:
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
            return 204, None
        assert method == "GET"
        return 200, list(self.rows)


class EnterpriseSmokeTests(unittest.TestCase):
    KEY = "sb_secret_" + "x" * 32

    def test_modern_key_uses_only_apikey(self):
        self.assertEqual(auth_headers(self.KEY), {"apikey": self.KEY})
        with self.assertRaises(ValueError):
            auth_headers("sb_publishable_" + "x" * 32)

    def test_full_cycle_and_cleanup(self):
        server = FakeServer()
        result = run_smoke(self.KEY, server)
        self.assertTrue(result["ok"])
        self.assertTrue(result["oversized_rejected"])
        self.assertTrue(result["malformed_utf8_rejected"])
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

    def test_cleanup_failure_is_visible(self):
        result = run_smoke(self.KEY, FakeServer(fail_delete=True))
        self.assertFalse(result["ok"])
        self.assertFalse(result["cleanup_verified"])
        self.assertTrue(result["synthetic_email_for_cleanup"].endswith("@example.invalid"))


if __name__ == "__main__":
    unittest.main()
