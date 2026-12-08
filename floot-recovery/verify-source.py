#!/usr/bin/env python3
"""Verify the project-specific mirror against the captured Floot checksums."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE / "mirror")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    manifest = json.loads((HERE / "provider-source-manifest.json").read_text(encoding="utf-8"))
    matched = 0
    errors = []
    for item in manifest["files"]:
        name = item["path"]
        rel = Path(name)
        try:
            if rel.is_absolute() or ".." in rel.parts:
                raise ValueError("invalid path")
            target = root / rel
            if not target.resolve(strict=True).is_relative_to(root) or any((root.joinpath(*rel.parts[:i])).is_symlink() for i in range(1, len(rel.parts)+1)):
                raise ValueError("unexpected link")
            if hashlib.sha256(target.read_bytes()).hexdigest() != item["sha256"]:
                raise ValueError("SHA-256 mismatch")
            matched += 1
        except (OSError, ValueError) as exc:
            errors.append(f"{name}: {exc}")
    for error in errors:
        print(error)
    print(f"{matched}/{len(manifest['files'])} Floot source files verified")
    return int(bool(errors))

if __name__ == "__main__":
    raise SystemExit(main())
