#!/usr/bin/env python3
"""Generate a dependency-free Buyer Gate starter integration scaffold.

This tool creates only files for a buyer-controlled technical gate. It performs
no network requests, collects no credentials, and makes no acceptance or payment
claim.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


POLICY = {
    "schema": "agent-economy.buyer-gate/1",
    "requirements": [
        {
            "id": "handoff-status",
            "type": "text_contains",
            "path": "handoff.txt",
            "needle": "READY_FOR_REVIEW",
        }
    ],
}

WORKFLOW = """name: Buyer Gate starter

on:
  pull_request:
  push:

permissions:
  contents: read

jobs:
  buyer-gate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262
        with:
          persist-credentials: false
      - name: Verify independently pinned acceptance policy
        uses: aymanaseriai-cell/agent-economy-os-2047/buyer-gate@YOUR_REVIEWED_COMMIT_SHA
        with:
          policy: .buyer/approved-policy.json
          policy-sha256: YOUR_SEPARATELY_PINNED_POLICY_SHA256
          root: .
          report: buyer-gate-report.json
      - uses: actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02
        if: always()
        with:
          name: buyer-gate-report
          path: buyer-gate-report.json
"""

HANDOFF = """This scaffold is for local syntax and delivery rehearsal only.

The separately approved buyer policy controls technical requirements.
Replace the policy SHA, action commit SHA, and handoff artifact before use.

Limits:
- local checks do not verify buyer identity or authority
- passing checks do not verify agent execution or source freshness
- passing checks do not prove independent provenance or payment
"""


def generate(output: Path) -> dict:
    if output.is_symlink():
        raise ValueError("OUTPUT_DIRECTORY_SYMLINK_NOT_ALLOWED")
    output = output.expanduser().absolute()
    files = {
        ".buyer/approved-policy.json": json.dumps(POLICY, indent=2) + "\n",
        ".github/workflows/buyer-gate.yml": WORKFLOW,
        "handoff.txt": "READY_FOR_REVIEW\n",
        "BUYER_GATE_STARTER.md": HANDOFF,
        "README.md": (
            "# Buyer Gate starter\n\n"
            "1. Have the buyer approve `.buyer/approved-policy.json`.\n"
            "2. Retain the exact policy SHA separately from the agent/output checkout.\n"
            "3. Replace `YOUR_REVIEWED_COMMIT_SHA` and "
            "`YOUR_SEPARATELY_PINNED_POLICY_SHA256` in the workflow.\n"
            "4. Review the workflow permissions and report path before enabling CI.\n\n"
            "This scaffold does not independently verify buyer approval, execution, "
            "provenance, or payment.\n"
        ),
    }

    if output.exists() and not output.is_dir():
        raise ValueError("OUTPUT_PATH_NOT_DIRECTORY")
    conflicts = []
    for relative, content in files.items():
        path = output / relative
        current = output
        parts = Path(relative).parts
        for index, segment in enumerate(parts):
            current = current / segment
            if current.is_symlink():
                raise ValueError("OUTPUT_PATH_SYMLINK_NOT_ALLOWED")
            if index < len(parts) - 1 and current.exists() and not current.is_dir():
                raise ValueError("OUTPUT_PARENT_NOT_DIRECTORY")
        if path.exists():
            conflicts.append(relative)
    if conflicts:
        raise FileExistsError("OUTPUT_FILES_ALREADY_EXIST: " + ", ".join(sorted(conflicts)))

    output.mkdir(parents=True, exist_ok=True)
    for relative, content in files.items():
        path = output / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    return {"output": str(output), "files": sorted(files)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a local Buyer Gate starter scaffold")
    parser.add_argument("--output", type=Path, default=Path("buyer-gate-starter"))
    args = parser.parse_args()
    try:
        result = generate(args.output)
    except (OSError, ValueError) as exc:
        print(f"STARTER_SCAFFOLD_FAIL: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
