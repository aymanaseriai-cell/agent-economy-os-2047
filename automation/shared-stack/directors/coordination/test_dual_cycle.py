import tempfile
import unittest
from pathlib import Path
from dual_cycle import cycle, BUSINESSES
from local_handoff import connect, enqueue


class DualCycleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = str(Path(tmp.name) / 'queue.db')
        self.db = connect(self.path)
        self.addCleanup(self.db.close)

    def test_both_businesses_and_all_directors(self):
        fixtures = {
            'operations': {'kind': 'validate_batch', 'ids': ['a', 'b']},
            'technology': {'kind': 'hash_text', 'text': 'asset'},
            'marketing': {'kind': 'seo_html', 'html': '<title>A</title><h1>A</h1>'},
            'sales': {'kind': 'qualify_lead'},
            'finance': {'kind': 'check_budget', 'cost': '0', 'cap': '0'},
        }
        for business in BUSINESSES:
            for director, payload in fixtures.items():
                enqueue(self.db, f'{business}/{director}', business, director, payload)
        results = cycle(self.path)
        self.assertEqual([r['processed'] for r in results], [5, 5])
        self.assertEqual([r['failed'] for r in results], [0, 0])
        self.assertEqual(self.db.execute("SELECT count(*) FROM jobs WHERE state='done'").fetchone()[0], 10)
        self.assertEqual([r['processed'] for r in cycle(self.path)], [0, 0])

    def test_limit_and_failure(self):
        for i in range(2):
            enqueue(self.db, f'bad{i}', 'AEONOMY', 'finance', {'kind': 'unknown'})
        results = cycle(self.path)
        self.assertEqual([r['processed'] for r in results], [1, 0])
        self.assertEqual(results[0]['failed'], 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM jobs WHERE state='queued'").fetchone()[0], 1)

    def test_reject_unbounded_cycle(self):
        for limit in (0, 81):
            with self.assertRaises(ValueError):
                cycle(self.path, limit)


if __name__ == '__main__':
    unittest.main()
