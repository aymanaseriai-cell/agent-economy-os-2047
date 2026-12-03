"""Offline checks for the temporary public intake hold and homepage links."""
from html.parser import HTMLParser
from pathlib import Path
import unittest

PAGE = Path(__file__).resolve().parents[1] / "docs" / "design-partner.html"


class IntakeParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.links = []
        self.csp = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append(tag)
        if tag == "a":
            self.links.append(attrs.get("href"))
        if tag == "meta" and attrs.get("http-equiv", "").lower() == "content-security-policy":
            self.csp = attrs.get("content", "")


class EnterpriseIntakeContractTests(unittest.TestCase):
    def setUp(self):
        self.html = PAGE.read_text(encoding="utf-8")
        self.parser = IntakeParser()
        self.parser.feed(self.html)

    def test_private_intake_is_visibly_paused_and_noninteractive(self):
        self.assertIn("Private intake temporarily paused.", self.html)
        self.assertIn("does not collect or transmit your contact information", self.html)
        for tag in ("form", "input", "textarea", "select", "button", "script"):
            self.assertNotIn(tag, self.parser.tags)

    def test_no_data_submission_or_privileged_credentials(self):
        for directive in ("connect-src 'none'", "script-src 'none'", "form-action 'none'"):
            self.assertIn(directive, self.parser.csp)
        self.assertNotIn("/agent-enterprise-pilot/apply", self.html)
        self.assertNotIn("/enterprise-inquiry-preview", self.html)
        self.assertNotIn("SUPABASE_SERVICE_ROLE_KEY", self.html)
        self.assertNotRegex(self.html, r"sb_secret_[A-Za-z0-9_-]{8,}")

    def test_public_fallback_preserves_privacy_boundary(self):
        link = "https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/new?template=service-request.yml"
        self.assertIn(link, self.parser.links)
        self.assertIn("GitHub Issues are public", self.html)
        self.assertIn("Do not post your email", self.html)
        self.assertIn("Nothing is transferred automatically", self.html)
        self.assertIn("No payment", self.html)
        self.assertIn("GitHub sign-in is required", self.html)

    def test_design_partner_has_independent_free_routes(self):
        self.assertIn("./index.html", self.parser.links)
        self.assertIn("https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/new?template=evidence-challenge.yml", self.parser.links)
        self.assertIn("https://github.com/aymanaseriai-cell/agent-economy-os-2047/tree/main/buyer-gate", self.parser.links)
        self.assertNotIn("floot.app", self.html)
        self.assertNotIn("supabase.co", self.html)
        pilot = (PAGE.parent / "ENTERPRISE_EVIDENCE_PILOT.md").read_text(encoding="utf-8")
        self.assertIn("GitHub sign-in required", pilot)
        self.assertNotIn("supabase.co/functions/v1/", pilot)

    def test_cutover_fit_route_does_not_collect_or_send_data(self):
        self.assertIn("evidence-demo.html", self.parser.links)
        self.assertTrue((PAGE.parent / "evidence-demo.html").is_file())
        self.assertIn("This page does not send or store answers.", self.html)
        self.assertIn("trusted private conversation", self.html)
        self.assertIn("stop here rather than posting private details publicly", self.html)
        self.assertIn("Who owns the go/no-go decision (role only)", self.html)
        self.assertFalse(any(link.startswith("mailto:") for link in self.parser.links))

    def test_home_links_bounded_starter_offer_and_rehearsal(self):
        home = (PAGE.parent / "index.html").read_text(encoding="utf-8")
        for filename in ("STARTER_INTEGRATION_OFFER.md", "STARTER_DELIVERY_REHEARSAL.md"):
            self.assertIn('href="https://github.com/aymanaseriai-cell/agent-economy-os-2047/blob/main/docs/' + filename + '"', home)
            self.assertTrue((PAGE.parent / filename).is_file())
        self.assertIn("$49 indicative", home)
        self.assertIn("open-source tool remains free", home)
        self.assertIn("lawful contracting, invoicing and payment arrangements", home)

    def test_home_exposes_free_synthetic_evidence_challenge(self):
        home = (PAGE.parent / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/new?template=evidence-challenge.yml"', home)
        self.assertIn("The evidence challenge uses synthetic examples only", home)
        self.assertIn("GitHub sign-in is required", home)
        self.assertIn("All issue requests are public; no payment is required", home)
        self.assertIn("does not inspect your actual system", home)


if __name__ == "__main__":
    unittest.main()
