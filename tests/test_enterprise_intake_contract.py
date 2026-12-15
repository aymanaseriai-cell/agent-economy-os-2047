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
        link = "https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/112"
        self.assertIn(link, self.parser.links)
        self.assertIn("GitHub Issues are public", self.html)
        self.assertIn("Do not post your email", self.html)
        self.assertIn("Nothing is transferred automatically", self.html)
        self.assertIn("No payment", self.html)
        self.assertIn("Running the trial needs no account", self.html)
        self.assertIn("posting optional public feedback requires GitHub sign-in", self.html)
        self.assertIn("Do not open a service-request form for this trial.", self.html)
        self.assertNotIn("template=service-request.yml", self.html)

    def test_design_partner_has_independent_free_routes(self):
        self.assertIn("./index.html", self.parser.links)
        self.assertIn("cutover-replay.html", self.parser.links)
        self.assertTrue((PAGE.parent / "cutover-replay.html").is_file())
        self.assertIn("https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/112", self.parser.links)
        self.assertNotIn("template=evidence-challenge.yml", self.html)
        self.assertIn("Do not substitute customer or untrusted files.", self.html)
        self.assertIn("new report filename", self.html)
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

    def test_home_routes_buyer_gate_to_the_free_local_trial(self):
        home = (PAGE.parent / "index.html").read_text(encoding="utf-8")
        parser = IntakeParser()
        parser.feed(home)
        repo = "https://github.com/aymanaseriai-cell/agent-economy-os-2047"
        self.assertIn(repo + "/releases/tag/v0.1.0", parser.links)
        self.assertIn(repo + "/releases/tag/v0.1.0#run-the-free-local-example", parser.links)
        self.assertIn("published v0.1.0 beta is for bundled synthetic files only", home)
        self.assertIn("new, unused report filename", home)
        self.assertIn("do not substitute customer or untrusted artifacts", home)
        self.assertIn(repo + "/issues/112", parser.links)
        self.assertIn("./evidence-demo.html", parser.links)
        self.assertIn("Run Buyer Gate locally (free)", home)
        self.assertIn("open-source tool remains free", home)
        self.assertIn("Do not send cryptocurrency or make any payment now.", home)
        self.assertIn("Public GitHub requests must not contain personal or confidential data.", home)
        for link in parser.links:
            self.assertNotIn("template=service-request.yml", link or "")
            self.assertNotIn("STARTER_INTEGRATION_OFFER.md", link or "")
        for tag in ("form", "input", "iframe", "script"):
            self.assertNotIn(tag, parser.tags)
        self.assertNotRegex(home, r"\$[\d,.]+\s+indicative")
        for filename in ("STARTER_INTEGRATION_OFFER.md", "STARTER_DELIVERY_REHEARSAL.md"):
            self.assertTrue((PAGE.parent / filename).is_file())

    def test_home_exposes_free_synthetic_evidence_challenge(self):
        home = (PAGE.parent / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/new?template=evidence-challenge.yml"', home)
        self.assertIn("The evidence challenge uses synthetic examples only", home)
        self.assertIn("GitHub sign-in is required", home)
        self.assertIn("All issue requests are public; no payment is required", home)
        self.assertIn("does not inspect your actual system", home)


    def test_migration_checklist_discoverability(self):
        from xml.etree import ElementTree
        docs = PAGE.parent
        filename = "workflow-migration-validation-checklist.html"
        canonical = "https://aymanaseriai-cell.github.io/agent-economy-os-2047/" + filename
        checklist = (docs / filename).read_text(encoding="utf-8")
        home = IntakeParser()
        home.feed((docs / "index.html").read_text(encoding="utf-8"))
        self.assertIn(filename, [link.removeprefix("./") for link in home.links if link])
        locations = [node.text for node in ElementTree.parse(docs / "sitemap.xml").getroot().iter()
                     if node.tag.rsplit("}", 1)[-1] == "loc"]
        self.assertEqual(locations.count(canonical), 1)
        self.assertIn('rel="canonical" href="' + canonical + '"', checklist)
        parser = IntakeParser()
        parser.feed(checklist)
        for target in ("index.html", "cutover-replay.html", "evidence-demo.html"):
            self.assertIn(target, parser.links)
            self.assertTrue((docs / target).is_file())
        for tag in ("form", "input", "script", "iframe"):
            self.assertNotIn(tag, parser.tags)
        self.assertIn("All examples below are fictional", checklist)

    def test_trial_pages_link_to_checklist_and_downloadable_cases(self):
        import csv
        from collections import Counter

        docs = PAGE.parent
        checklist = "workflow-migration-validation-checklist.html"
        for name in ("evidence-demo.html", "cutover-replay.html"):
            page = IntakeParser()
            page.feed((docs / name).read_text(encoding="utf-8"))
            self.assertIn(checklist, page.links, msg=name)

        page = IntakeParser()
        page.feed((docs / checklist).read_text(encoding="utf-8"))
        download = "cutover-decision-template.csv"
        self.assertIn(download, page.links)
        with (docs / download).open(encoding="utf-8", newline="") as handle:
            examples = list(csv.DictReader(handle))
        self.assertEqual(len(examples), 4)
        expected = Counter(["A USD 50", "B USD 30"])
        for row in examples:
            with self.subTest(example=row["scenario"]):
                self.assertEqual(Counter(row["expected_events"].split("; ")), expected)
                self.assertIn(row["observation_complete"], ("yes", "no"))
                observed = Counter(row["observed_events"].split("; "))
                if row["observation_complete"] == "no":
                    decision = "inconclusive"
                elif observed != expected:
                    decision = "hold"
                else:
                    decision = "eligible_for_further_review"
                self.assertEqual(row["decision"], decision)
        self.assertCountEqual([r["decision"] for r in examples],
                              ["eligible_for_further_review", "hold", "hold", "inconclusive"])


if __name__ == "__main__":
    unittest.main()
