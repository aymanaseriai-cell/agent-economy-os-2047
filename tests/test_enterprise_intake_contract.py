"""Offline checks for the public design-partner form; no network or credentials."""
from html.parser import HTMLParser
from pathlib import Path
import unittest

PAGE = Path(__file__).resolve().parents[1] / "docs" / "design-partner.html"


class IntakeParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields = {}
        self.options = {}
        self.select = None
        self.form = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form" and attrs.get("id") == "inquiry":
            self.form = attrs
        if tag in ("input", "textarea", "select") and "name" in attrs:
            self.fields[attrs["name"]] = attrs
        if tag == "select":
            self.select = attrs.get("name")
        if tag == "option" and self.select and attrs.get("value"):
            self.options.setdefault(self.select, set()).add(attrs["value"])

    def handle_endtag(self, tag):
        if tag == "select":
            self.select = None


class EnterpriseIntakeContractTests(unittest.TestCase):
    def setUp(self):
        self.html = PAGE.read_text(encoding="utf-8")
        self.parser = IntakeParser()
        self.parser.feed(self.html)

    def test_expected_fields_and_consent(self):
        self.assertIsNotNone(self.parser.form)
        fields = self.parser.fields
        self.assertEqual(set(fields), {
            "organization", "contact_email", "buyer_type",
            "agent_volume_band", "use_case", "consent_for_reply", "website"
        })
        for name in set(fields) - {"website"}:
            self.assertIn("required", fields[name])
        self.assertEqual(fields["consent_for_reply"]["type"], "checkbox")
        self.assertNotIn("checked", fields["consent_for_reply"])
        self.assertEqual(fields["contact_email"]["type"], "email")
        self.assertEqual(fields["website"]["tabindex"], "-1")

    def test_input_bounds_match_preview_contract(self):
        fields = self.parser.fields
        self.assertEqual(fields["organization"]["minlength"], "2")
        self.assertEqual(fields["organization"]["maxlength"], "120")
        self.assertEqual(fields["contact_email"]["maxlength"], "254")
        self.assertEqual(fields["use_case"]["minlength"], "30")
        self.assertEqual(fields["use_case"]["maxlength"], "1000")

    def test_allowed_values_match_preview_contract(self):
        self.assertEqual(self.parser.options["buyer_type"], {
            "agent_builder", "marketplace", "fintech", "wallet_provider",
            "strategic_buyer", "technology_partner", "other"
        })
        self.assertEqual(self.parser.options["agent_volume_band"], {
            "exploring", "1-99", "100-999", "1000+"
        })

    def test_submission_has_bounded_payload_and_duplicate_guard(self):
        self.assertIn('if(button.disabled)return;', self.html)
        self.assertIn('new TextEncoder().encode(payload).byteLength>8192', self.html)
        self.assertIn('body:payload,redirect:"error"', self.html)
        self.assertIn('res.status===413', self.html)
        self.assertIn('res.status===429', self.html)

    def test_public_fallback_is_explicit_and_does_not_forward_form(self):
        link = "https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/new?template=service-request.yml"
        self.assertIn('href="' + link + '"', self.html)
        self.assertIn("GitHub Issues are public", self.html)
        self.assertIn("Nothing is transferred automatically", self.html)
        self.assertIn("do not copy your email", self.html)
        script = self.html.split("<script>", 1)[1].split("</script>", 1)[0]
        self.assertNotIn(link, script)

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

    def test_no_privileged_preview_or_secret_in_public_page(self):
        self.assertNotIn("/enterprise-inquiry-preview", self.html)
        self.assertNotIn("SUPABASE_SERVICE_ROLE_KEY", self.html)
        self.assertNotRegex(self.html, r"sb_secret_[A-Za-z0-9_-]{8,}")
        self.assertIn('credentials:"omit"', self.html)
        self.assertIn("form-action 'none'", self.html)


if __name__ == "__main__":
    unittest.main()
