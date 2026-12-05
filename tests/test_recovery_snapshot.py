"""Offline integrity regression for the reviewed, redacted recovery snapshot.

Git blob identifiers pin accidental changes; this is not a signature, proof of
deployed byte parity, historical database backup, or release authorization.
Intentional archive edits require a reviewed manifest update.
"""
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "recovery/floot/README.md": "57bbf3c80429607b509e120d551d76aaad918d51",
    "recovery/floot/helpers/recoveryDemo.spec.tsx": "cca9fbd2908260d3dfefeb53d6e238375315f1e1",
    "recovery/floot/helpers/useDebounce.spec.tsx": "c20dc5bfe98cd8fa67cf2be5a4dd5c3393e86c36",
    "recovery/floot/helpers/useDebounce.tsx": "489e75c6afa828d145388682bca8f0f54519fb31",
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


class PortableShape(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.csp = []
        self.external_loads = []
        self.forms = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.links.append(attrs.get("href", ""))
        if tag == "meta" and attrs.get("http-equiv", "").lower() == "content-security-policy":
            self.csp.append(attrs.get("content", ""))
        if tag in {"form", "input", "textarea", "iframe", "object", "embed"}:
            self.forms.append(tag)
        if any(name in attrs for name in ("src", "srcset", "action", "ping")) or tag == "link":
            self.external_loads.append(tag)


class RecoverySnapshotTests(unittest.TestCase):
    def test_reviewed_archive_bytes(self):
        for relative, expected in sorted(EXPECTED.items()):
            with self.subTest(path=relative):
                self.assertEqual(git_blob_id(read_regular_file(ROOT, relative)), expected)

    def test_portable_recovery_keeps_free_offline_entry_contract(self):
        html = read_regular_file(ROOT, "recovery/floot/portable.html").decode("utf-8")
        shape = PortableShape()
        shape.feed(html)
        prefix = "https://github.com/aymanaseriai-cell/agent-economy-os-2047"
        self.assertIn(prefix + "/releases/tag/v0.1.0#run-the-free-local-example", shape.links)
        self.assertIn(prefix + "/issues/112", shape.links)
        self.assertTrue(all(x == "#demo" or x == prefix or x.startswith(prefix + "/") for x in shape.links))
        self.assertFalse(any("service-request" in x or "checkout" in x or "payment" in x for x in shape.links))
        self.assertEqual(shape.forms, [])
        self.assertEqual(shape.external_loads, [])
        self.assertEqual(len(shape.csp), 1)
        directives = {part.strip() for part in shape.csp[0].split(";")}
        self.assertTrue({"default-src 'none'", "form-action 'none'", "base-uri 'none'"} <= directives)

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
