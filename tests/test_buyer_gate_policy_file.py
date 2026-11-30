"""Regression tests for bounded regular-file reads of buyer policies."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "buyer-gate"))
import check as gate


class BuyerPolicyFileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.policy = self.root / "policy.json"
        self.policy.write_bytes(b"{}")

    def test_regular_file(self):
        self.assertEqual(gate._read_policy_bytes(self.policy), b"{}")

    def test_bounded_read(self):
        self.policy.write_bytes(b"x" * (gate.MAX_POLICY_BYTES + 9))
        self.assertEqual(len(gate._read_policy_bytes(self.policy)), gate.MAX_POLICY_BYTES + 1)

    def test_missing_file(self):
        self.policy.unlink()
        with self.assertRaises(FileNotFoundError):
            gate._read_policy_bytes(self.policy)

    def test_directory_rejected(self):
        with self.assertRaisesRegex(gate.GateError, "UNSUPPORTED_POLICY_TYPE"):
            gate._read_policy_bytes(self.root)

    @unittest.skipUnless(os.name == "posix", "POSIX symlink test")
    def test_initial_symlink_rejected(self):
        link = self.root / "link"
        link.symlink_to(self.policy)
        with self.assertRaisesRegex(gate.GateError, "UNSUPPORTED_POLICY_TYPE"):
            gate._read_policy_bytes(link)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "POSIX FIFO test")
    def test_initial_fifo_rejected_before_open(self):
        fifo = self.root / "fifo"
        os.mkfifo(fifo)
        with patch.object(gate.os, "open", side_effect=AssertionError("must not open FIFO")):
            with self.assertRaisesRegex(gate.GateError, "UNSUPPORTED_POLICY_TYPE"):
                gate._read_policy_bytes(fifo)

    @unittest.skipUnless(hasattr(os, "O_NONBLOCK") and hasattr(os, "mkfifo"), "POSIX nonblocking open")
    def test_replacement_fifo_rejected_after_open(self):
        real_open = os.open
        def replace_and_open(path, flags):
            self.assertTrue(flags & os.O_NONBLOCK)
            Path(path).unlink()
            os.mkfifo(path)
            return real_open(path, flags)
        with patch.object(gate.os, "open", side_effect=replace_and_open):
            with self.assertRaisesRegex(gate.GateError, "UNSUPPORTED_POLICY_TYPE"):
                gate._read_policy_bytes(self.policy)

    @unittest.skipUnless(hasattr(os, "O_NOFOLLOW"), "POSIX nofollow open")
    def test_replacement_symlink_rejected_at_open(self):
        target = self.root / "other"
        target.write_bytes(b"{}")
        real_open = os.open
        def replace_and_open(path, flags):
            self.assertTrue(flags & os.O_NOFOLLOW)
            Path(path).unlink()
            Path(path).symlink_to(target)
            return real_open(path, flags)
        with patch.object(gate.os, "open", side_effect=replace_and_open):
            with self.assertRaises(OSError):
                gate._read_policy_bytes(self.policy)

    def test_descriptor_closed_even_when_fstat_fails(self):
        real_close = os.close
        with patch.object(gate.os, "fstat", side_effect=OSError("synthetic")):
            with patch.object(gate.os, "close", wraps=real_close) as close:
                with self.assertRaises(OSError):
                    gate._read_policy_bytes(self.policy)
                close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
