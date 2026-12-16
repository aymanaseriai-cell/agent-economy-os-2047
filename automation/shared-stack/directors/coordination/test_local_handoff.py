import concurrent.futures
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import local_handoff as queue


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = str(Path(self.tmp.name) / 'jobs.db')
        self.db = queue.connect(self.path)
        self.addCleanup(self.db.close)

    def add(self, job='j1', business='AEONOMY', director='sales'):
        queue.enqueue(self.db, job, business, director, {'kind': 'offline-test'})

    def test_idempotent_enqueue(self):
        self.add()
        self.add()
        self.assertEqual(self.db.execute('SELECT count(*) FROM jobs').fetchone()[0], 1)
        with self.assertRaises(ValueError):
            self.add(business='Aseri Systems')

    def test_invalid_scope(self):
        with self.assertRaises(ValueError):
            self.add(business='unknown')
        with self.assertRaises(ValueError):
            self.add(director='unknown')

    def test_director_isolation(self):
        self.add(director='marketing')
        self.assertIsNone(queue.claim(self.db, 'worker', 'sales'))
        self.assertEqual(queue.claim(self.db, 'worker', 'marketing')['id'], 'j1')

    def test_concurrent_claim(self):
        self.add()
        def attempt(owner):
            db = queue.connect(self.path)
            try:
                return queue.claim(db, owner, 'sales')
            finally:
                db.close()
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(attempt, map(str, range(8))))
        self.assertEqual(sum(result is not None for result in results), 1)

    def test_completion_token(self):
        self.add()
        job = queue.claim(self.db, 'worker', 'sales')
        with self.assertRaises(ValueError):
            queue.complete(self.db, 'j1', 'wrong-token', {})
        queue.complete(self.db, 'j1', job['token'], {'ok': True})
        self.assertIsNone(queue.claim(self.db, 'other', 'sales'))
        with self.assertRaises(ValueError):
            queue.complete(self.db, 'j1', job['token'], {})

    def test_expired_claim_needs_review(self):
        self.add()
        with patch.object(queue.time, 'time', return_value=100):
            job = queue.claim(self.db, 'worker', 'sales', seconds=1)
        with patch.object(queue.time, 'time', return_value=102):
            self.assertEqual(queue.expired(self.db)[0]['id'], 'j1')
            self.assertIsNone(queue.claim(self.db, 'other', 'sales'))
            with self.assertRaises(ValueError):
                queue.complete(self.db, 'j1', job['token'], {})

    def test_800_jobs_across_two_businesses(self):
        directors = ('operations', 'technology', 'marketing', 'sales', 'finance')
        for business in ('AEONOMY', 'Aseri Systems'):
            for director in directors:
                for index in range(80):
                    self.add(f'{business}/{director}/{index}', business, director)
        for director in directors:
            claimed = 0
            while (job := queue.claim(self.db, 'local-test', director)) is not None:
                queue.complete(self.db, job['id'], job['token'], {'simulated': True})
                claimed += 1
            self.assertEqual(claimed, 160)
        self.assertEqual(self.db.execute("SELECT count(*) FROM jobs WHERE state='done'").fetchone()[0], 800)


if __name__ == '__main__':
    unittest.main()
