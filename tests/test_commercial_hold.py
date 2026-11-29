"""Offline public payment hold regression checks."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class CommercialHoldTests(unittest.TestCase):
    def test_legacy_docs_carry_explicit_hold(self):
        for name in ("README.md", "docs/AGENT402_BUYER_ROUTE.md"):
            content = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn("PAYMENT HOLD", content)
            self.assertIn("do not pay these legacy x402 routes", content)
            self.assertIn("46278837512", content)
            self.assertIn("does not mean the hold is enforced", content)

    def test_public_offer_does_not_request_payment(self):
        home = (ROOT / "docs/index.html").read_text(encoding="utf-8")
        self.assertIn("Do not send cryptocurrency or make any payment now.", home)
        self.assertIn("open-source tool remains free", home)

if __name__ == "__main__":
    unittest.main()
