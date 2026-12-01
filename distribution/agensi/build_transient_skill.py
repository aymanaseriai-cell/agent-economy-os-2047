#!/usr/bin/env python3
"""Separate deterministic transient-delivery review archive; never publishes."""
import argparse
import hashlib
import zipfile
from pathlib import Path
from build_skill import ROOT

FILES = {
    "SKILL.md": ROOT / "distribution/agensi/transient/SKILL.md",
    "scripts/check.py": ROOT / "buyer-gate/check.py",
    "LICENSE.txt": ROOT / "LICENSE",
}
PIN = "0e60ddf4c65f3080c8bdf4f6c7dc8082c512a1f1754f8913713a84e7e6e0394a"
OUTPUT = ROOT / "dist/buyer-gate-transient-review.zip"

def build(destination):
    destination = Path(destination).resolve()
    if destination in {p.resolve() for p in FILES.values()}:
        raise ValueError("OUTPUT_MUST_NOT_OVERWRITE_SOURCE")
    data = {}
    for name, path in FILES.items():
        if path.is_symlink() or not path.is_file():
            raise ValueError("INVALID_PACKAGE_SOURCE")
        content = path.read_bytes()
        content.decode("utf-8", errors="strict")
        if len(content) > 1000000 or b"\x00" in content:
            raise ValueError("INVALID_TEXT_PACKAGE")
        data[name] = content
    if hashlib.sha256(data["scripts/check.py"]).hexdigest() != PIN:
        raise ValueError("CHECKER_PIN_MISMATCH")
    if PIN.encode() not in data["SKILL.md"]:
        raise ValueError("SKILL_PIN_MISSING")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name in sorted(data):
            info=zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o644<<16
            z.writestr(info,data[name],compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    return hashlib.sha256(destination.read_bytes()).hexdigest()

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=OUTPUT)
    print("TRANSIENT_REVIEW_ONLY_SHA256="+build(parser.parse_args().out))
