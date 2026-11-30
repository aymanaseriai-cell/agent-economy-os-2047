"""Bounded descriptor checks for agent artifact files."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'buyer-gate'))
import check as gate


class ArtifactFileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.artifact = self.root / 'artifact.json'
        self.artifact.write_bytes(b'{}')

    def test_regular_read(self):
        self.assertEqual(gate.byte_artifact(self.artifact), b'{}')

    def test_regular_descriptor(self):
        fd = gate._open_regular_artifact(self.artifact)
        try:
            self.assertEqual(os.read(fd, 2), b'{}')
        finally:
            os.close(fd)

    def test_missing_file(self):
        self.artifact.unlink()
        with self.assertRaisesRegex(gate.GateError, 'MISSING_FILE'):
            gate.byte_artifact(self.artifact)

    def test_directory(self):
        with self.assertRaisesRegex(gate.GateError, 'MISSING_FILE'):
            gate.byte_artifact(self.root)

    def test_large_file(self):
        self.artifact.write_bytes(b'x' * (gate.MAX_ARTIFACT_BYTES + 1))
        with self.assertRaisesRegex(gate.GateError, 'FILE_TOO_LARGE'):
            gate.byte_artifact(self.artifact)

    @unittest.skipUnless(os.name == 'posix', 'POSIX symlink')
    def test_symlink(self):
        link = self.root / 'link'
        link.symlink_to(self.artifact)
        with self.assertRaisesRegex(gate.GateError, 'SYMLINK_NOT_ALLOWED'):
            gate.byte_artifact(link)

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'POSIX FIFO')
    def test_fifo(self):
        self.artifact.unlink()
        os.mkfifo(self.artifact)
        with patch.object(gate.os, 'open', side_effect=AssertionError('must not open FIFO')):
            with self.assertRaisesRegex(gate.GateError, 'UNSUPPORTED_ARTIFACT_TYPE'):
                gate.byte_artifact(self.artifact)

    @unittest.skipUnless(hasattr(os, 'O_NONBLOCK') and hasattr(os, 'mkfifo'), 'POSIX')
    def test_replaced_fifo(self):
        real_open = os.open
        def replace(path, flags):
            self.assertTrue(flags & os.O_NONBLOCK)
            Path(path).unlink()
            os.mkfifo(path)
            return real_open(path, flags)
        with patch.object(gate.os, 'open', side_effect=replace):
            with self.assertRaisesRegex(gate.GateError, 'UNSUPPORTED_ARTIFACT_TYPE'):
                gate.byte_artifact(self.artifact)

    @unittest.skipUnless(hasattr(os, 'O_NOFOLLOW'), 'POSIX')
    def test_replaced_symlink(self):
        target = self.root / 'target'
        target.write_bytes(b'{}')
        real_open = os.open
        def replace(path, flags):
            self.assertTrue(flags & os.O_NOFOLLOW)
            Path(path).unlink()
            Path(path).symlink_to(target)
            return real_open(path, flags)
        with patch.object(gate.os, 'open', side_effect=replace):
            with self.assertRaises(OSError):
                gate.byte_artifact(self.artifact)

    def test_descriptor_closed_on_stat_error(self):
        with patch.object(gate.os, 'fstat', side_effect=OSError('synthetic')):
            with patch.object(gate.os, 'close', wraps=os.close) as close:
                with self.assertRaises(OSError):
                    gate.byte_artifact(self.artifact)
                close.assert_called_once()

    def test_file_growth_after_stat(self):
        real_fstat = os.fstat
        def grow(fd):
            initial = real_fstat(fd)
            self.artifact.write_bytes(b'x' * (gate.MAX_ARTIFACT_BYTES + 10))
            return initial
        with patch.object(gate.os, 'fstat', side_effect=grow):
            with self.assertRaisesRegex(gate.GateError, 'FILE_TOO_LARGE'):
                gate.byte_artifact(self.artifact)


if __name__ == '__main__':
    unittest.main()
