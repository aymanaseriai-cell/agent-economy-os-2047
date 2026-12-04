"""Offline integrity regression for the reviewed, redacted recovery snapshot.

Git blob identifiers pin accidental changes; this is not a signature, proof of
deployed byte parity, historical database backup, or release authorization.
Intentional archive edits require a reviewed manifest update.
"""
import hashlib
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "recovery/floot/README.md": "34614176f0a5175e49bf9c1dd54ed355001ad683",
    "recovery/floot/base.css": "a44b6e9e740cb1529f9e9b85d2382422dc550fe7",
    "recovery/floot/pages/_index.module.css": "715735386abebed3250b3cf5ffe8ea2e08687aa3",
    "recovery/floot/pages/_index.tsx": "0fb22dd2fd8d73787096d60e9b86152876ed56a4",
    "recovery/floot/static/__dev/design-principles.md": "89734ce9ffe22a020351f7871fad437b9f85f403",
    "recovery/floot/portable.html": "e5c6c187fc2cd71ac08a4e8b96388c0ca75eeb14",
    "recovery/supabase/README.md": "bb9df8fb59f656bc8c96da7b4d8f3d0e32e9c3f2",
    "recovery/supabase/functions/bountytruth-preview/core.mjs": "b082f159d1fcb7bf730738f00455ec5f40ba4c25",
    "recovery/supabase/functions/bountytruth-preview/index.ts": "fcee5a8410da3603a6252b8dfdd3c9d8f954dfe0",
    "recovery/supabase/functions/enterprise-inquiry-preview/index.ts": "558616a28894829f2fa6f81642e8dce66a808234",
    "recovery/supabase/functions/work-covenant-rebuild-preview/core.mjs": "454b9832dd1ec9456077d0dc6a815cca459cbe67",
    "recovery/supabase/functions/work-covenant-rebuild-preview/index.ts": "8460649ec3c4bae6dea90b642e7e073cfe6aad24",
}


def git_blob_id(data):
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest()


def read_regular_file(root, relative):
    path = root
    for component in Path(relative).parts:
        if component in ("..", ".", "/"):
            raise ValueError("invalid snapshot path")
        path = path / component
        if path.is_symlink():
            raise ValueError("symlink in snapshot path")
    if not path.is_file():
        raise ValueError("missing or non-regular snapshot file")
    return path.read_bytes()


class RecoverySnapshotTests(unittest.TestCase):
    def test_reviewed_archive_bytes(self):
        for relative, expected in sorted(EXPECTED.items()):
            with self.subTest(path=relative):
                self.assertEqual(git_blob_id(read_regular_file(ROOT, relative)), expected)

    def test_digest_detects_changes(self):
        self.assertEqual(git_blob_id(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
        self.assertNotEqual(git_blob_id(b"example"), git_blob_id(b"example\n"))

    def test_missing_and_symlink_paths_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaises(ValueError):
                read_regular_file(root, "missing")
            (root / "real").write_bytes(b"example")
            self.assertEqual(read_regular_file(root, "real"), b"example")
            try:
                (root / "link").symlink_to(root / "real")
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable on this platform")
            with self.assertRaises(ValueError):
                read_regular_file(root, "link")


if __name__ == "__main__":
    unittest.main()
