"""Keep the public roadmap synchronized with its canonical Markdown source."""
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest

DOCS = Path(__file__).resolve().parents[1] / "docs"


class RoadmapParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.quarters = {}
        self.current = None
        self.parts = []
        self.links = []
        self.progress = []
        self.tags = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append(tag)
        if tag == "a":
            self.links.append(attrs.get("href"))
        if tag == "progress":
            self.progress.append(attrs)
        if tag == "details" and "data-quarter" in attrs:
            self.current = attrs["data-quarter"]
            if self.current in self.quarters:
                raise AssertionError("duplicate quarter")
            self.parts = []

    def handle_data(self, data):
        if self.current:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "details" and self.current:
            self.quarters[self.current] = " ".join(self.parts)
            self.current = None


class StrategicRoadmapTests(unittest.TestCase):
    def setUp(self):
        self.html = (DOCS / "index.html").read_text(encoding="utf-8")
        self.source = (DOCS / "ROADMAP_2027_2029.md").read_text(encoding="utf-8")
        self.parser = RoadmapParser()
        self.parser.feed(self.html)

    def test_all_quarters_match_canonical_source(self):
        year = None
        expected = {}
        for line in self.source.splitlines():
            match = re.match(r"^## (20\d\d) — (.+)$", line)
            if match:
                year = match.group(1)
                self.assertIn(match.group(2), self.html)
            row = re.match(r"^\| (Q[1-4]) \| (.+?) \| (.+?) \|$", line)
            if row:
                quarter, deliverable, evidence = row.groups()
                expected[f"{year}-{quarter}"] = (deliverable, evidence)
        self.assertEqual(len(expected), 12)
        self.assertEqual(list(self.parser.quarters), list(expected))
        for key, (deliverable, evidence) in expected.items():
            self.assertIn(deliverable, self.parser.quarters[key])
            self.assertIn(evidence, self.parser.quarters[key])
            self.assertIn("Planned", self.parser.quarters[key])

    def test_evidence_boundary_and_source_link(self):
        self.assertEqual(len(self.parser.progress), 1)
        self.assertEqual(self.parser.progress[0]["value"], "0")
        self.assertEqual(self.parser.progress[0]["max"], "12")
        self.assertIn("0 of 12 quarterly milestones marked verified", self.html)
        self.assertIn("not a measure of existing engineering progress", self.html)
        self.assertIn("not a financial forecast", self.html)
        self.assertIn("#strategic-roadmap", self.parser.links)
        repo = "https://github.com/aymanaseriai-cell/agent-economy-os-2047"
        for path in ("/blob/main/docs/ROADMAP_2027_2029.md", "/issues/98", "/releases/tag/v0.1.0", "/actions/runs/47550944443"):
            self.assertIn(repo + path, self.parser.links)
        self.assertNotIn(repo + "/issues/99", self.parser.links)
        self.assertNotIn("#99", self.source)
        self.assertNotIn("#99", self.html)
        baseline = self.html.split('class="panel roadmap-baseline"', 1)[1].split("</aside>", 1)[0]
        self.assertIn("not completed roadmap quarters, paid adoption, or production readiness", baseline)
        self.assertNotIn("<progress", baseline)
        for tag in ("script", "form", "iframe"):
            self.assertNotIn(tag, self.parser.tags)
        for directive in ("connect-src 'none'", "form-action 'none'", "default-src 'none'"):
            self.assertIn(directive, self.html)


if __name__ == "__main__":
    unittest.main()
