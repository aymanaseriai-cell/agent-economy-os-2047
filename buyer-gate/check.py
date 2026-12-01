#!/usr/bin/env python3
"""Offline, buyer-pinned acceptance checks for AI-agent deliverables.

A reproducible check against caller-supplied bytes. This program NEVER proves
buyer identity, task execution, provenance, current source freshness or payment.
No external network, executable loading, or private information collection.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
import secrets
import stat
import sys
from pathlib import Path
from decimal import Decimal, InvalidOperation

SCHEMA = "agent-economy.buyer-gate/1"
HEX = re.compile(r"^[0-9a-f]{64}$")
ID = re.compile(r"^[a-z][a-z0-9_-]{1,47}$")
SAFE_PATH = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_./-]{0,179}$")
ALLOWED = {"file_exists", "file_sha256", "json_pointer_equals", "text_contains"}
MAX_POLICY_BYTES = 64 * 1024
MAX_ARTIFACT_BYTES = 4 * 1024 * 1024
MAX_REQUIREMENTS = 30
MAX_JSON_NUMBER_CHARS = 4096
MAX_JSON_DEPTH = 128
# Conservative structural budget before allocating a decoded object tree.
MAX_JSON_STRUCTURAL_TOKENS = 100_000
_JSON_MARKERS = re.compile(r'["\\{}\[\],:]')
# Security-critical path traversal must not silently fall back to string paths.
DIR_FD_SUPPORTED = (os.open in os.supports_dir_fd and os.stat in os.supports_dir_fd
                    and os.stat in os.supports_follow_symlinks
                    and all(hasattr(os, x) for x in ("O_DIRECTORY", "O_NOFOLLOW", "O_NONBLOCK")))


class GateError(ValueError):
    pass


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _validate_artifact_path(relative: str) -> None:
    if not isinstance(relative, str) or not SAFE_PATH.fullmatch(relative):
        raise GateError("INVALID_ARTIFACT_PATH")
    if "\\" in relative or "//" in relative or any(x in (".", "..") for x in relative.split("/")):
        raise GateError("INVALID_ARTIFACT_PATH")
    if relative.startswith("/") or relative.startswith(".git/"):
        raise GateError("INVALID_ARTIFACT_PATH")


def protected_file(root: Path, relative: str) -> Path:
    _validate_artifact_path(relative)
    base = root.resolve(strict=True)
    current = base
    for segment in relative.split("/"):
        current = current / segment
        try:
            mode = current.lstat().st_mode
        except FileNotFoundError:
            return current
        if stat.S_ISLNK(mode):
            raise GateError("SYMLINK_NOT_ALLOWED")
        if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
            raise GateError("UNSUPPORTED_ARTIFACT_TYPE")
    resolved = current.resolve(strict=False)
    try:
        resolved.relative_to(base)
    except ValueError as exc:
        raise GateError("ARTIFACT_OUTSIDE_ROOT") from exc
    return current


def _open_regular_artifact(path: Path) -> int:
    # Reject special files before opening and verify the opened descriptor.
    # O_NONBLOCK and O_NOFOLLOW harden final-component replacement on POSIX.
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError as exc:
        raise GateError("MISSING_FILE") from exc
    if stat.S_ISLNK(mode):
        raise GateError("SYMLINK_NOT_ALLOWED")
    if not stat.S_ISREG(mode):
        raise GateError("MISSING_FILE" if stat.S_ISDIR(mode) else "UNSUPPORTED_ARTIFACT_TYPE")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(path, flags)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise GateError("UNSUPPORTED_ARTIFACT_TYPE")
        if info.st_nlink != 1:
            raise GateError("HARDLINK_ARTIFACT_NOT_ALLOWED")
        if info.st_size > MAX_ARTIFACT_BYTES:
            raise GateError("FILE_TOO_LARGE")
    except BaseException:
        os.close(fd)
        raise
    return fd


def _open_root(root: Path) -> int:
    if not DIR_FD_SUPPORTED:
        raise GateError("SECURE_PATH_TRAVERSAL_UNSUPPORTED")
    # The caller chooses the trusted root. Do not follow a symlink replacing
    # the final root component after resolve; pin the opened directory object.
    return os.open(root.resolve(strict=True), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)


def _open_artifact_beneath(root_fd: int, relative: str) -> int:
    _validate_artifact_path(relative)
    directory_fd = os.dup(root_fd)
    try:
        segments = relative.split("/")
        for segment in segments[:-1]:
            # Each open is relative to the previous pinned directory object.
            next_fd = os.open(segment, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                              dir_fd=directory_fd)
            os.close(directory_fd)
            directory_fd = next_fd
        leaf = segments[-1]
        try:
            mode = os.stat(leaf, dir_fd=directory_fd, follow_symlinks=False).st_mode
        except FileNotFoundError as exc:
            raise GateError("MISSING_FILE") from exc
        if stat.S_ISLNK(mode):
            raise GateError("SYMLINK_NOT_ALLOWED")
        if not stat.S_ISREG(mode):
            raise GateError("MISSING_FILE" if stat.S_ISDIR(mode) else "UNSUPPORTED_ARTIFACT_TYPE")
        fd = os.open(leaf, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory_fd)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                raise GateError("UNSUPPORTED_ARTIFACT_TYPE")
            if info.st_nlink != 1:
                raise GateError("HARDLINK_ARTIFACT_NOT_ALLOWED")
            if info.st_size > MAX_ARTIFACT_BYTES:
                raise GateError("FILE_TOO_LARGE")
        except BaseException:
            os.close(fd)
            raise
        return fd
    finally:
        os.close(directory_fd)


def byte_artifact(path: Path) -> bytes:
    return _read_artifact_fd(_open_regular_artifact(path))


def _read_artifact_fd(fd: int) -> bytes:
    # Takes ownership of fd, including on failure.
    try:
        before = os.fstat(fd)
        if before.st_nlink != 1:
            raise GateError("HARDLINK_ARTIFACT_NOT_ALLOWED")
        if before.st_size > MAX_ARTIFACT_BYTES:
            raise GateError("FILE_TOO_LARGE")
        with os.fdopen(fd, "rb", closefd=False) as handle:
            data = handle.read(MAX_ARTIFACT_BYTES + 1)
        if len(data) > MAX_ARTIFACT_BYTES:
            raise GateError("FILE_TOO_LARGE")
        after = os.fstat(fd)
        if after.st_nlink != 1:
            raise GateError("HARDLINK_ARTIFACT_NOT_ALLOWED")
        # Best-effort mutation detection, not an atomic filesystem snapshot.
        def fingerprint(info):
            return (info.st_dev, info.st_ino, info.st_size,
                    info.st_mtime_ns, info.st_ctime_ns, info.st_nlink)
        if fingerprint(before) != fingerprint(after) or len(data) != after.st_size:
            raise GateError("ARTIFACT_CHANGED_DURING_READ")
        return data
    finally:
        os.close(fd)


def _validate_pointer(pointer):
    if (not isinstance(pointer, str) or not pointer.startswith("/")
            or len(pointer) > 150 or re.search(r"~(?![01])", pointer)):
        raise GateError("INVALID_JSON_POINTER")


def pointer_value(obj, pointer: str):
    _validate_pointer(pointer)
    cursor = obj
    for raw in pointer.split("/")[1:]:
        key = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(cursor, dict) and key in cursor:
            cursor = cursor[key]
        elif isinstance(cursor, list) and re.fullmatch(r"0|[1-9][0-9]*", key) and int(key) < len(cursor):
            cursor = cursor[int(key)]
        else:
            raise GateError("POINTER_NOT_FOUND")
    return cursor


def _limit_json_structure(text):
    """Count structural punctuation outside strings before json.loads.

    This is a resource preflight, not a JSON grammar validator. Escaped quotes
    and punctuation in strings do not count. The decoder still validates syntax.
    """
    count = 0
    in_string = False
    skip_until = 0
    for marker in _JSON_MARKERS.finditer(text):
        if marker.start() < skip_until:
            continue
        char = marker.group()
        if in_string:
            if char == "\\":
                skip_until = marker.start() + 2
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        if char != "\\":
            count += 1
            if count > MAX_JSON_STRUCTURAL_TOKENS:
                raise GateError("JSON_STRUCTURE_LIMIT_EXCEEDED")


def strict_json(text):
    _limit_json_structure(text)
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result
    def reject_constant(value):
        raise ValueError("non-finite JSON constant")
    def bounded_int(value):
        if len(value) > MAX_JSON_NUMBER_CHARS:
            raise ValueError("JSON number too long")
        return int(value)
    def exact_decimal(value):
        if len(value) > MAX_JSON_NUMBER_CHARS:
            raise ValueError("JSON number too long")
        try:
            parsed = Decimal(value)
        except (InvalidOperation, ValueError) as exc:
            raise ValueError("invalid JSON decimal") from exc
        if not parsed.is_finite():
            raise ValueError("non-finite JSON decimal")
        return parsed
    result = json.loads(text, object_pairs_hook=unique, parse_constant=reject_constant,
                        parse_float=exact_decimal, parse_int=bounded_int)
    # Iterator stack retains at most one iterator per nesting level.
    stack = [iter((result,))]
    while stack:
        try:
            value = next(stack[-1])
        except StopIteration:
            stack.pop()
            continue
        if len(stack) > MAX_JSON_DEPTH:
            raise ValueError("JSON too deep")
        if isinstance(value, dict) and value:
            stack.append(iter(value.values()))
        elif isinstance(value, list) and value:
            stack.append(iter(value))
    return result


def _read_policy_bytes(policy_path: Path) -> bytes:
    # Reject special files before opening; on POSIX also defend against a
    # final-component replacement with a symlink or FIFO before open().
    if not stat.S_ISREG(policy_path.lstat().st_mode):
        raise GateError("UNSUPPORTED_POLICY_TYPE")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(policy_path, flags)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise GateError("UNSUPPORTED_POLICY_TYPE")
        if before.st_nlink != 1:
            raise GateError("HARDLINK_POLICY_NOT_ALLOWED")
        with os.fdopen(fd, "rb", closefd=False) as handle:
            content = handle.read(MAX_POLICY_BYTES + 1)
        if os.fstat(fd).st_nlink != 1:
            raise GateError("HARDLINK_POLICY_NOT_ALLOWED")
        return content
    finally:
        os.close(fd)


def load_policy(policy_path: Path, expected_digest: str):
    if not isinstance(expected_digest, str) or not HEX.fullmatch(expected_digest):
        raise GateError("INVALID_POLICY_PIN")
    content = _read_policy_bytes(policy_path)
    if len(content) > MAX_POLICY_BYTES:
        raise GateError("POLICY_TOO_LARGE")
    actual = sha(content)
    if actual != expected_digest:
        raise GateError("POLICY_PIN_MISMATCH")
    try:
        policy = strict_json(content.decode("utf-8"))
    except MemoryError as exc:
        raise GateError("JSON_RESOURCE_EXHAUSTED") from exc
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise GateError("INVALID_POLICY_JSON") from exc
    if not isinstance(policy, dict) or policy.get("schema") != SCHEMA:
        raise GateError("INVALID_POLICY_SCHEMA")
    reqs = policy.get("requirements")
    if not isinstance(reqs, list) or not (1 <= len(reqs) <= MAX_REQUIREMENTS):
        raise GateError("INVALID_REQUIREMENT_COUNT")
    seen = set()
    for requirement in reqs:
        if not isinstance(requirement, dict):
            raise GateError("INVALID_REQUIREMENT")
        rid = requirement.get("id")
        kind = requirement.get("type")
        if not isinstance(rid, str) or not ID.fullmatch(rid) or rid in seen:
            raise GateError("INVALID_OR_DUPLICATE_ID")
        seen.add(rid)
        if not isinstance(kind, str) or kind not in ALLOWED:
            raise GateError("UNSUPPORTED_REQUIREMENT")
        if not isinstance(requirement.get("path"), str):
            raise GateError("INVALID_ARTIFACT_PATH")
        if kind == "file_sha256" and (
            not isinstance(requirement.get("expected_sha256"), str)
            or not HEX.fullmatch(requirement["expected_sha256"])
        ):
            raise GateError("INVALID_SHA256")
        if kind == "json_pointer_equals":
            pointer = requirement.get("pointer")
            _validate_pointer(pointer)
            if "expected" not in requirement or isinstance(requirement["expected"], (dict, list)):
                raise GateError("INVALID_EXPECTED_VALUE")
        if kind == "text_contains" and (
            not isinstance(requirement.get("needle"), str)
            or not (1 <= len(requirement["needle"]) <= 100)
        ):
            raise GateError("INVALID_TEXT_NEEDLE")
    return reqs, actual


class _ArtifactViews:
    """Derive each required representation once from the captured bytes.

    Cache failed decoding/parsing as well, without invalidating unrelated
    predicates (e.g. a digest check on a binary or malformed JSON file).
    The instance is scoped to one lexical artifact path.
    """
    def __init__(self, contents: bytes | None):
        self.contents = contents
        self.cache = {}

    def _get(self, key, factory):
        if key not in self.cache:
            try:
                self.cache[key] = (True, factory())
            except GateError as exc:
                self.cache[key] = (False, str(exc))
            except MemoryError:
                self.cache[key] = (False, "JSON_RESOURCE_EXHAUSTED")
            except (UnicodeError, ValueError, RecursionError):
                self.cache[key] = (False, "INVALID_ARTIFACT_CONTENT")
        ok, value = self.cache[key]
        if not ok:
            raise GateError(value)
        return value

    def digest(self):
        return self._get("digest", lambda: sha(self.contents))

    def text(self):
        return self._get("text", lambda: self.contents.decode("utf-8"))

    def json(self):
        return self._get("json", lambda: strict_json(self.text()))


def check(policy_path: Path, root: Path, expected_policy_digest: str) -> dict:
    report = {
        "schema": "agent-economy.buyer-gate-report/1",
        "policy_sha256": None, "policy_pin_matched": False,
        "local_checks_passed": False, "checked": 0, "results": [],
        "buyer_identity_verified": False, "buyer_authority_verified": False,
        "agent_execution_verified": False, "source_freshness_verified": False,
        "independent_provenance_verified": False, "payment_verified": False,
        "trust_boundary": (
            "A policy hash only anchors to the separately pinned bytes; it does "
            "not establish who pinned them. Results are local file comparisons, "
            "not independent buyer acceptance, execution or certified security."
        ),
    }
    try:
        requirements, actual_policy_hash = load_policy(policy_path, expected_policy_digest)
        report["policy_sha256"] = actual_policy_hash
        report["policy_pin_matched"] = True
        # Fail configuration before reading any input artifact.
        for r in requirements:
            protected_file(root, r["path"])
        root_fd = _open_root(root)
    except (GateError, OSError) as exc:
        report["errors"] = [str(exc) if isinstance(exc, GateError) else "POLICY_OR_ROOT_IO_ERROR"]
        return report

    # All predicates for one lexical path must inspect the same captured bytes.
    # Group by path to bound retained artifact bytes to one file at a time;
    # keep the original policy ordering in the final report.
    groups = {}
    verdicts = []
    for index, r in enumerate(requirements):
        groups.setdefault(r["path"], []).append((index, r))
        verdicts.append({"id": r["id"], "type": r["type"], "path": r["path"], "result": "FAIL"})
    try:
        for relative, entries in groups.items():
            contents = None
            try:
                fd = _open_artifact_beneath(root_fd, relative)
                if any(r["type"] != "file_exists" for _, r in entries):
                    contents = _read_artifact_fd(fd)
                else:
                    os.close(fd)
            except (GateError, OSError, ValueError) as exc:
                reason = str(exc) if isinstance(exc, GateError) else "INVALID_ARTIFACT_CONTENT"
                for index, _ in entries:
                    verdicts[index]["reason"] = reason
                continue
            views = _ArtifactViews(contents)
            for index, r in entries:
                verdict = verdicts[index]
                try:
                    if r["type"] == "file_exists":
                        verdict["result"] = "PASS"
                    elif r["type"] == "file_sha256":
                        verdict["result"] = "PASS" if views.digest() == r["expected_sha256"] else "FAIL"
                    elif r["type"] == "text_contains":
                        verdict["result"] = "PASS" if r["needle"] in views.text() else "FAIL"
                    elif r["type"] == "json_pointer_equals":
                        value = pointer_value(views.json(), r["pointer"])
                        verdict["result"] = (
                            "PASS" if type(value) is type(r["expected"]) and value == r["expected"] else "FAIL"
                        )
                except (GateError, OSError, UnicodeError, ValueError, RecursionError) as exc:
                    verdict["reason"] = str(exc) if isinstance(exc, GateError) else "INVALID_ARTIFACT_CONTENT"
            # Release derived representations before opening the next path.
            del views, contents
    finally:
        os.close(root_fd)
    report["results"] = verdicts

    report["checked"] = len(report["results"])
    report["local_checks_passed"] = all(x["result"] == "PASS" for x in report["results"])
    return report



def write_new_report(path: Path, payload: str) -> None:
    """Publish complete bytes without replacing an existing directory entry.

    Requires a trusted, pre-existing output directory and POSIX dir-fd support.
    This does not authenticate the report or prevent later authorized edits.
    """
    if not DIR_FD_SUPPORTED or os.link not in os.supports_dir_fd:
        raise GateError("SECURE_REPORT_OUTPUT_UNSUPPORTED")
    absolute = path.absolute()
    if ".." in absolute.parts or not absolute.name:
        raise GateError("INVALID_REPORT_PATH")
    parent_fd = os.open(absolute.anchor, os.O_RDONLY | os.O_DIRECTORY)
    temp_name = None
    try:
        for segment in absolute.parts[1:-1]:
            next_fd = os.open(segment, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                              dir_fd=parent_fd)
            os.close(parent_fd)
            parent_fd = next_fd
        candidate = ".buyer-report-" + secrets.token_hex(16)
        fd = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=parent_fd)
        temp_name = candidate
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload.encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())
        # A hard link publishes complete bytes and fails if the destination
        # already exists, including symlinks and hardlinks. Never overwrite.
        os.link(temp_name, absolute.name, src_dir_fd=parent_fd,
                dst_dir_fd=parent_fd, follow_symlinks=False)
    finally:
        try:
            if temp_name is not None:
                os.unlink(temp_name, dir_fd=parent_fd)
        finally:
            os.close(parent_fd)


def main() -> int:
    p = argparse.ArgumentParser(description="Buyer-pinned AI agent file acceptance gate (offline)")
    p.add_argument("policy", type=Path)
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--policy-sha256", required=True, help="Expected hash pinned independently of agent output")
    p.add_argument("--json-out", type=Path, help="New report file in a trusted existing directory; never overwrites")
    args = p.parse_args()
    r = check(args.policy, args.root, args.policy_sha256)
    payload = json.dumps(r, ensure_ascii=False, indent=2) + "\n"
    if args.json_out:
        try:
            write_new_report(args.json_out, payload)
        except (GateError, OSError, UnicodeError):
            print("REPORT_OUTPUT_FAILED: choose a new file in a trusted existing directory", file=sys.stderr)
            return 1
    print(payload)
    # Hosted GitHub Actions job summary, never infer third-party authority.
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        try:
            with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as f:
                f.write("### Agent Economy — Buyer-pinned local checks\n\n")
                f.write("Result: **" + ("PASS" if r["local_checks_passed"] else "FAIL") + "**\n\n")
                f.write("Independent provenance, buyer acceptance, source freshness and payment: **NOT VERIFIED**.\n\n")
        except OSError:
            pass
    return 0 if r["local_checks_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
