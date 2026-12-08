import copy
import unittest
from examples.work_covenant_live_quickstart import (
    check, CONTRACT, CONTRACT_ID, SAMPLE, SCHEMA, PROOFS, NoRedirect, unique_pairs)

class QuickstartTests(unittest.TestCase):
    def fixture(self, *, change=None, provider="cloudflare-local-v4"):
        calls = []
        def client(path, payload=None):
            calls.append((path, copy.deepcopy(payload)))
            if path == "/demo":
                r = {"ok": True, "schema": SCHEMA, "status": "compiled",
                     "contract_id": CONTRACT_ID, "contract": copy.deepcopy(CONTRACT),
                     "sample_submission": copy.deepcopy(SAMPLE)}
            else:
                i = len(calls) - 2
                r = {"ok": True, "schema": SCHEMA, "contract_id": CONTRACT_ID,
                     "proof_id": PROOFS[i], "status": ("local_checks_passed", "local_checks_failed")[i],
                     "results": [{"id": "report_exists", "pass": True, "type": "artifact_exists", "evidence_basis": "supplied_bytes"},
                                 {"id": "status_ok", "pass": not i, "type": "json_pointer_equals", "evidence_basis": "supplied_bytes"}, {"id": "report_test", "pass": True, "type": "test_summary", "evidence_basis": "unverified_self_report"}],
                     "evidence_covers_supplied_bytes_only": True,
                     "has_unverified_self_reports": True,
                     "buyer_acceptance_verified": False, "payment_verified": False,
                     "onchain_settlement_verified": False}
            if change:
                change(path, len(calls), r)
            return r, provider
        return client, calls

    def test_fixed_positive_and_negative(self):
        client, calls = self.fixture()
        result = check(client)
        self.assertEqual(len(calls), 3)
        self.assertEqual(calls[1][1]["submission"], SAMPLE)
        self.assertEqual(calls[2][1]["submission"]["artifacts"][0]["content"], '{"ok":false}')
        self.assertFalse(result["payment_verified"])
        self.assertFalse(result["customer_adoption_verified"])

    def test_demo_drift_refuses_all_posts(self):
        client, calls = self.fixture(change=lambda p,n,r: r["sample_submission"]["artifacts"].append({"name":"other","content":"do not reflect"}) if n == 1 else None)
        with self.assertRaisesRegex(RuntimeError, "Pinned demo drift"):
            check(client)
        self.assertEqual(len(calls), 1)

    def test_unknown_provider_refuses_all_posts(self):
        client, calls = self.fixture(provider="unknown")
        with self.assertRaisesRegex(RuntimeError, "Unknown provider"):
            check(client)
        self.assertEqual(len(calls), 1)

    def test_tampered_pass_refused(self):
        client, _ = self.fixture(change=lambda p,n,r: r.update(status="local_checks_passed") if n == 3 else None)
        with self.assertRaisesRegex(RuntimeError, "Unexpected evaluation"):
            check(client)

    def test_nonobject_criterion_refused_without_second_post(self):
        for malformed in (None, 7, "status_ok", []):
            with self.subTest(malformed=malformed):
                def change(path, n, response):
                    if n == 2:
                        response["results"][1] = malformed
                client, calls = self.fixture(change=change)
                with self.assertRaisesRegex(RuntimeError, "Unexpected criteria"):
                    check(client)
                self.assertEqual(len(calls), 2)

    def test_unearned_payment_refused(self):
        client, _ = self.fixture(change=lambda p,n,r: r.update(payment_verified=True) if n == 2 else None)
        with self.assertRaisesRegex(RuntimeError, "Unsupported payment"):
            check(client)

    def test_missing_or_false_evidence_scope_refused(self):
        for field in ("evidence_covers_supplied_bytes_only", "has_unverified_self_reports"):
            for value in (False, 1, None):
                with self.subTest(field=field, value=value):
                    def change(path, n, response):
                        if n == 2:
                            if value is None:
                                response.pop(field)
                            else:
                                response[field] = value
                    client, calls = self.fixture(change=change)
                    with self.assertRaisesRegex(RuntimeError, "Unexpected evidence scope"):
                        check(client)
                    self.assertEqual(len(calls), 2)

    def test_mislabeled_self_report_refused(self):
        def change(path, n, response):
            if n == 2:
                response["results"][2]["evidence_basis"] = "independently_verified"
        client, calls = self.fixture(change=change)
        with self.assertRaisesRegex(RuntimeError, "Unexpected evidence basis"):
            check(client)
        self.assertEqual(len(calls), 2)

    def test_proof_drift_refused(self):
        client, _ = self.fixture(change=lambda p,n,r: r.update(proof_id="0"*64) if n == 2 else None)
        with self.assertRaisesRegex(RuntimeError, "Pinned proof drift"):
            check(client)

    def test_redirect_and_duplicate_keys_refused(self):
        with self.assertRaisesRegex(RuntimeError, "Redirect refused"):
            NoRedirect().redirect_request(None, None, 302, "", {}, "https://other.invalid")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            unique_pairs([("x", 1), ("x", 2)])

if __name__ == "__main__":
    unittest.main()
