import unittest
from web_quality import audit
class WebQualityTests(unittest.TestCase):
    def test_good(self):
        self.assertEqual(audit('<title>Offer</title><meta name="description" content="Offer details"><link rel="canonical" href="https://example.com/"><h1>Offer</h1><img alt="">')['failed'],[])
    def test_empty(self):
        self.assertEqual(len(audit('')['failed']),4)
    def test_duplicate(self):
        self.assertFalse(audit('<h1>A</h1><h1>B</h1>')['checks']['one_h1'])
    def test_duplicate_titles(self):
        self.assertFalse(audit('<title>A</title><title>B</title>')['checks']['nonempty_title'])
    def test_empty_title(self):
        self.assertFalse(audit('<title> </title>')['checks']['nonempty_title'])
    def test_title_one_empty_one_nonempty(self):
        self.assertFalse(audit('<title></title><title>Offer</title>')['checks']['nonempty_title'])
    def test_image(self):
        self.assertEqual(audit('<img src="x"><img alt="">')['missing_alt'],1)
    def test_malformed_attributes(self):
        self.assertFalse(audit('<meta name="description" content>')['checks']['one_nonempty_description'])
    def test_limit(self):
        with self.assertRaises(ValueError): audit('x'*2_000_001)
if __name__=='__main__': unittest.main()
