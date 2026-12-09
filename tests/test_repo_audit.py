import re
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'automation'))
from repo_audit import analyze, markdown_report
from issue_router import SERVICE_ACK, TRIAL_URL, find_repo, build_response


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

    def test_acknowledged_service_request_only_routes_to_free_opt_in(self):
        def unexpected_fetch(path):
            self.fail("Service requests must not audit repositories")
        body = ("### Public GitHub repository\n\nhttps://github.com/example/demo\n\n"
                "### Public, non-sensitive scope\n\nDO_NOT_ECHO\n\n"
                "### Public submission acknowledgement\n\n- [x] " + SERVICE_ACK)
        response = build_response({"title": "[Service request] test", "body": body}, fetch=unexpected_fetch)
        self.assertIn("/issues/112", response)
        self.assertIn("No quote, order or payment is requested", response)
        self.assertNotIn("DO_NOT_ECHO", response)
        self.assertNotIn("USD", response)
        self.assertNotIn("Checklist score", response)

    def test_service_requires_exact_checked_form_acknowledgement(self):
        for body in (
            "", None,
            "### Public submission acknowledgement\n\n- [ ] " + SERVICE_ACK,
            "### Unrelated heading\n\n- [x] " + SERVICE_ACK,
            "### Public submission acknowledgement\n\n- [x] Different words",
        ):
            with self.subTest(body=body):
                self.assertIsNone(build_response({"title": "[Service request] test", "body": body}))

    def test_service_consent_unique_final_field(self):
        heading = "### Public submission acknowledgement\n\n"
        accepted = heading + "- [x] " + SERVICE_ACK
        rejected = heading + "- [ ] " + SERVICE_ACK
        def unexpected_fetch(path):
            self.fail("Service intake must not fetch repository data")
        for body in (accepted, accepted.replace("\n", "\r\n"), accepted.replace("[x]", "[X]")):
            with self.subTest(body=body):
                self.assertIn(TRIAL_URL, build_response(
                    {"title": "[Service request] test", "body": body}, fetch=unexpected_fetch))
        for body in (
            accepted + "\n\n" + rejected,
            rejected + "\n\n" + accepted,
            accepted + "\n\nExtra text",
            accepted + "\n- [ ] " + SERVICE_ACK,
            "### Optional context\n\n- [x] " + SERVICE_ACK + "\n\n" + rejected,
            "x" * 16001 + "\n\n" + accepted,
        ):
            with self.subTest(body=body[:300]):
                self.assertIsNone(build_response(
                    {"title": "[Service request] test", "body": body}, fetch=unexpected_fetch))

    def test_service_form_scope_and_router_contract(self):
        # Check the deliberately small template without adding a YAML dependency.
        form = (Path(__file__).resolve().parents[1] / ".github" /
                "ISSUE_TEMPLATE" / "service-request.yml").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^  - type: (\w+)$", form, re.M),
                         ["markdown", "checkboxes"])
        self.assertIn(TRIAL_URL, form)
        title = re.search(r'^title: "([^"]+)"$', form, re.M).group(1)
        self.assertEqual(title, "[Service request] ")
        heading = re.search(r"^      label: (.+)$", form, re.M).group(1)
        self.assertEqual(heading, "Public submission acknowledgement")
        ack = re.search(r"^        - label: (.+)$", form, re.M).group(1)
        self.assertEqual(ack, SERVICE_ACK)
        self.assertIn("          required: true", form)
        def unexpected_fetch(path):
            self.fail("Free evaluation intake must not fetch repository data")
        for mark in ("x", "X", " "):
            with self.subTest(mark=mark):
                body = f"### {heading}\n\n- [{mark}] {ack}"
                response = build_response({"title": title + "Example", "body": body},
                                          fetch=unexpected_fetch)
                if mark == " ":
                    self.assertIsNone(response)
                else:
                    self.assertIn(TRIAL_URL, response)
                    self.assertNotIn("USD", response)

    def test_free_audit_still_requires_public_repo(self):
        response = build_response({"title": "[Free audit] please check", "body": "_No response_"}, fetch=fake_fetch)
        self.assertIn("Please include a full public repository link", response)
        self.assertNotIn("USD $750", response)

    def test_free_audit_rejects_non_repository_url(self):
        for url in ("https://github.com/example/demo/issues/12", "https://github.com/example/demo?x=1"):
            with self.subTest(url=url):
                def unexpected_fetch(path):
                    self.fail("Must not audit a non-repository URL")
                response = build_response({"title": "[Free audit] demo", "body": url}, fetch=unexpected_fetch)
                self.assertIn("Please include a full public repository link", response)

    def test_does_not_respond_unrelated(self):
        self.assertIsNone(build_response({'title': 'Bug: broken'}))

if __name__ == '__main__':
    unittest.main()
