import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'automation'))
from repo_audit import analyze, markdown_report
from issue_router import find_repo, build_response


ACK = "\n\n### Public submission acknowledgement\n\n- [x] I understand this issue is public and is not a contract or payment authorization."


def fake_fetch(path):
    if '/git/trees/' in path:
        return {"truncated": False, "tree": [{"path": name, "type": "blob"} for name in [
            'README.md', 'LICENSE', 'SECURITY.md', '.github/workflows/ci.yml',
            '.github/ISSUE_TEMPLATE/free-repo-audit.yml', '.github/dependabot.yml']]}
    return {"private": False, "default_branch": "main", "description": "demo", "license": {"key": "mit"}}


class RepoAuditTests(unittest.TestCase):
    def test_all_signals(self):
        report = analyze('example/demo', fetch=fake_fetch)
        self.assertEqual(report['score'], 100)
        self.assertIn('100/100', markdown_report(report))

    def test_no_private_repos(self):
        with self.assertRaisesRegex(ValueError, 'public'):
            analyze('example/private', fetch=lambda path: {"private": True})

    def test_bad_slugs(self):
        for x in ['https://evil.com/x', 'x/../../bad', 'x/y?evil=1', 'x/y/z']:
            with self.subTest(x=x), self.assertRaises(ValueError):
                analyze(x, fetch=fake_fetch)

    def test_issue_slug(self):
        self.assertEqual(find_repo('### Public GitHub repository\n\nhttps://github.com/acme/demo.git\n'), 'acme/demo')
        self.assertIsNone(find_repo('my private repo'))

    def test_response_contains_real_audit_not_paid_claim(self):
        response = build_response({"title": "[Free audit] test", "body": "https://github.com/example/demo"}, fetch=fake_fetch)
        self.assertIn('100/100', response)
        self.assertIn('No payment is taken', response)

    def test_enterprise_service_routes_to_enterprise_offer(self):
        choice = "Evaluate agent handoff evidence and buyer acceptance (enterprise audit)"
        body = "### What service do you want?\n\n" + choice + "\n\n### Public GitHub repository\n\nhttps://github.com/example/demo"
        response = build_response({"title": "[Service request] public agent evidence review", "body": body + ACK}, fetch=fake_fetch)
        self.assertIn("USD $750", response)
        self.assertIn("One qualification question", response)
        self.assertNotIn("USD $49", response)
        self.assertIn("NOT an invoice", response)

    def test_enterprise_service_without_public_repo_no_incorrect_requirement(self):
        body = ("### What service do you want?\n\n"
                "Evaluate agent handoff evidence and buyer acceptance (enterprise audit)"
                "\n\n### Public GitHub repository\n\n_No response_"
                "\n\n### Public, non-sensitive scope\n\n"
                "An AI agent produces a summary and we need reproducible acceptance tests.")
        response = build_response({"title": "[Service request] enterprise review", "body": body + ACK}, fetch=fake_fetch)
        self.assertIn("USD $750", response)
        self.assertIn("A public GitHub repository is optional", response)
        self.assertIn("No automated repository-readiness check was performed", response)
        self.assertNotIn("Please include a full public repository link", response)
        self.assertNotIn("Checklist score", response)

    def test_small_service_without_public_repo_no_incorrect_requirement(self):
        body = ("### What service do you want?\n\n"
                "Configure automated agent-evidence integrity checks"
                "\n\n### Public GitHub repository\n\n_No response_")
        response = build_response({"title": "[Service request] integration", "body": body + ACK}, fetch=fake_fetch)
        self.assertIn("USD $49", response)
        self.assertIn("A public GitHub repository is optional", response)
        self.assertNotIn("Please include a full public repository link", response)

    def test_starter_response_links_scope_and_rehearsal(self):
        response = build_response({
            "title": "[Service request] evidence integration",
            "body": "### What service do you want?\n\nConfigure automated agent-evidence integrity checks" + ACK
        }, fetch=fake_fetch)
        self.assertIn("USD $49", response)
        self.assertIn("STARTER_INTEGRATION_OFFER.md", response)
        self.assertIn("STARTER_DELIVERY_REHEARSAL.md", response)
        self.assertIn("NOT an invoice", response)
        self.assertIn("remains free", response)
        self.assertNotIn("USD $750", response)

    def test_unrelated_integration_does_not_claim_starter_scope(self):
        response = build_response({
            "title": "[Service request] other work",
            "body": "### What service do you want?\n\nAdd safer GitHub Actions CI automation" + ACK
        }, fetch=fake_fetch)
        self.assertIn("Custom integration request", response)
        self.assertNotIn("STARTER_DELIVERY_REHEARSAL.md", response)

    def test_free_audit_still_requires_public_repo(self):
        response = build_response({"title": "[Free audit] please check", "body": "_No response_"}, fetch=fake_fetch)
        self.assertIn("Please include a full public repository link", response)
        self.assertNotIn("USD $750", response)

    def test_service_scope_link_is_not_a_repository_request(self):
        body = ("### Public GitHub repository\n\n_No response_\n\n"
                "### Public, non-sensitive scope\n\nExample https://github.com/example/demo")
        def unexpected_fetch(path):
            self.fail("Must not audit incidental links")
        response = build_response({"title": "[Service request] demo", "body": body + ACK}, fetch=unexpected_fetch)
        self.assertIn("No automated repository-readiness check was performed", response)

    def test_free_audit_rejects_non_repository_url(self):
        for url in ("https://github.com/example/demo/issues/12", "https://github.com/example/demo?x=1"):
            with self.subTest(url=url):
                def unexpected_fetch(path):
                    self.fail("Must not audit a non-repository URL")
                response = build_response({"title": "[Free audit] demo", "body": url}, fetch=unexpected_fetch)
                self.assertIn("Please include a full public repository link", response)

    def test_free_preference_overrides_paid_scope(self):
        body = ("### What service do you want?\n\n"
                "Evaluate agent handoff evidence and buyer acceptance (enterprise audit)\n\n"
                "### Preferred next step\n\nHelp integrating the free Buyer Gate")
        response = build_response({"title": "[Service request] free", "body": body + ACK}, fetch=fake_fetch)
        self.assertIn("Free Buyer Gate integration help", response)
        self.assertNotIn("USD $750", response)
        self.assertNotIn("USD $49", response)

    def test_does_not_respond_unrelated(self):
        self.assertIsNone(build_response({'title': 'Bug: broken'}))

    def test_service_requires_exact_final_unique_ack_before_audit(self):
        base = "### Public GitHub repository\n\nhttps://github.com/example/demo"
        label = "I understand this issue is public and is not a contract or payment authorization."
        bad = [base, base + "\n\n- [x] " + label,
               base + ACK.replace("[x]", "[ ]"),
               base + ACK.replace(label, "Other consent"),
               base + ACK + "\n\n### Other section\n\ntext",
               base + ACK + ACK,
               base + "\n\n### Public, non-sensitive scope\n\n- [x] " + label + ACK.replace("[x]", "[ ]"),
               base + "\n\n" + "a" * 16001 + ACK]
        for body in bad + [None, {}]:
            with self.subTest(body_type=type(body).__name__):
                def unexpected_fetch(path):
                    self.fail("Must not inspect a repository without acknowledgement")
                self.assertIsNone(build_response({"title": "[Service request] test", "body": body}, fetch=unexpected_fetch))

    def test_service_accepts_form_acknowledgement_crlf_and_uppercase(self):
        body = ("### Public GitHub repository\n\nhttps://github.com/example/demo" + ACK.replace("[x]", "[X]")).replace("\n", "\r\n")
        result = build_response({"title": "[Service request] test", "body": body}, fetch=fake_fetch)
        self.assertIn("100/100", result)

    def test_explicit_starter_choice_routes_to_same_nonbinding_scope(self):
        body = ("### What service do you want?\n\nStarter: buyer-pinned output evidence, indicative 49 USD (public/synthetic only)" + ACK)
        result = build_response({"title": "[Service request] test", "body": body}, fetch=fake_fetch)
        self.assertIn("USD $49", result)
        self.assertIn("STARTER_INTEGRATION_OFFER.md", result)
        self.assertIn("NOT an invoice", result)
        self.assertNotIn("USD $750", result)
        free = body.replace(ACK, "\n\n### Preferred next step\n\nHelp integrating the free Buyer Gate" + ACK)
        self.assertIn("Free Buyer Gate integration help", build_response({"title": "[Service request] test", "body": free}, fetch=fake_fetch))

    def test_future_optional_followup_section_before_final_ack(self):
        label = "I request automated replies to my follow-up comments on this public GitHub issue."
        for value in ("x", " "):
            body = "### Public automated follow-up consent\n\n- [" + value + "] " + label
            with self.subTest(value=value):
                self.assertIsNone(build_response({"title": "[Service request] test", "body": body}, fetch=fake_fetch))
                self.assertIsNotNone(build_response({"title": "[Service request] test", "body": body + ACK}, fetch=fake_fetch))

    def test_template_preserves_mandatory_final_ack_and_new_starter(self):
        form = (Path(__file__).resolve().parents[1] / ".github/ISSUE_TEMPLATE/service-request.yml").read_text()
        self.assertEqual(form.count("id: public-consent"), 1)
        self.assertEqual(form.count("Starter: buyer-pinned output evidence, indicative 49 USD (public/synthetic only)"), 1)
        final = form.split("id: public-consent", 1)[1]
        self.assertIn("label: Public submission acknowledgement", final)
        self.assertIn("required: true", final)
        self.assertNotIn("\n  - type:", final)
        self.assertIn("id: desired-next-step", form)
        self.assertIn("id: acceptance-criteria", form)
        self.assertNotIn("id: automated-followup-consent", form)  # Inactive workflow stays out of public form.

if __name__ == '__main__':
    unittest.main()
