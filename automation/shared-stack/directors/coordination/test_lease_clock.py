import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import local_handoff as queue

class DelayedLock:
    """Advance a synthetic clock when SQLite acquires the write lock."""
    def __init__(self, db, clock):
        self.db, self.clock = db, clock
    def __enter__(self):
        self.db.__enter__()
        return self
    def __exit__(self, *args):
        return self.db.__exit__(*args)
    def execute(self, sql, args=()):
        result = self.db.execute(sql, args)
        if sql == 'BEGIN IMMEDIATE':
            self.clock[0] = 110
        return result

class LeaseClockTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = queue.connect(str(Path(tmp.name) / 'test.db'))
        self.addCleanup(self.db.close)
        queue.enqueue(self.db, 'one', 'AEONOMY', 'sales', {})

    def test_lease_starts_after_write_lock(self):
        clock = [100]
        with patch.object(queue.time, 'time', side_effect=lambda: clock[0]):
            job = queue.claim(DelayedLock(self.db, clock), 'worker', 'sales', seconds=5)
        self.assertEqual(job['expires'], 115)

    def test_expired_completion_rejected_after_write_lock(self):
        clock = [100]
        with patch.object(queue.time, 'time', side_effect=lambda: clock[0]):
            job = queue.claim(self.db, 'worker', 'sales', seconds=5)
            with self.assertRaises(ValueError):
                queue.complete(DelayedLock(self.db, clock), 'one', job['token'], {})
        self.assertEqual(self.db.execute('SELECT state FROM jobs').fetchone()[0], 'claimed')

    def test_completion_before_expiry_still_succeeds(self):
        with patch.object(queue.time, 'time', return_value=100):
            job = queue.claim(self.db, 'worker', 'sales', seconds=5)
        with patch.object(queue.time, 'time', return_value=104):
            queue.complete(self.db, 'one', job['token'], {'ok': True})
        self.assertEqual(self.db.execute('SELECT state FROM jobs').fetchone()[0], 'done')

if __name__ == '__main__':
    unittest.main()
