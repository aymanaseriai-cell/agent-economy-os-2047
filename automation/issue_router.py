#!/usr/bin/env python3
"""Respond to *inbound* audit/quote issues; no outbound spam or paid actions.

Workflow grants issues:write only in this repo. No customer source code is executed.
"""
import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from repo_audit import analyze, markdown_report
from evidence_challenge import build_evidence_response, form_value

MARKER = "<!-- agent-economy-automated-response-v1 -->"
URL_PATTERN = re.compile(r"https://github\.com/([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9_.-]{1,100})", re.IGNORECASE)


def find_repo(body):
    match = URL_PATTERN.search(body or "")
    if not match:
        return None
    name = match.group(2)
    if name.endswith(".git"):
        name = name[:-4]
    if not name or ".." in name:
        return None
    return match.group(1) + "/" + name


SERVICE_ACK_HEADING = "### Public submission acknowledgement"
SERVICE_ACK_LABEL = "I understand this issue is public and is not a contract or payment authorization."


def has_service_acknowledgement(body):
    """Require the final, unique acknowledgement section from the public form.

    This checks submitted text only; it cannot authenticate a checkbox event,
    buyer identity, consent to a contract, or payment authorization.
    """
    if not isinstance(body, str) or len(body) > 16000:
        return False
    lines = body.splitlines()
    headings = [i for i, line in enumerate(lines) if line.rstrip(" \t") == SERVICE_ACK_HEADING]
    if len(headings) != 1:
        return False
    tail = "\n".join(lines[headings[0] + 1:]).strip()
    return bool(re.fullmatch(r"- \[[xX]\] " + re.escape(SERVICE_ACK_LABEL), tail))


def build_response(issue, fetch=None):
    title = issue.get("title", "")
    if isinstance(title, str) and title.startswith("[Evidence challenge]"):
        return build_evidence_response(issue)
    category = "free" if title.startswith("[Free audit]") else "service" if title.startswith("[Service request]") else None
    if not category:
        return None
    body = issue.get("body", "")
    if category == "service" and not has_service_acknowledgement(body):
        return None
    # Only inspect the repository expressly supplied in the form field.
    # Preserve compatibility with old free-audit issues containing only a URL.
    supplied = form_value(body, "Public GitHub repository")
    if supplied is None and category == "free" and isinstance(body, str):
        supplied = body.strip()
    slug = find_repo(supplied) if isinstance(supplied, str) and URL_PATTERN.fullmatch(supplied) else None
    head = [MARKER, "Thanks for your request. This is an automated reply based on public GitHub information only.", ""]
    if slug:
        try:
            data = analyze(slug, fetch=fetch) if fetch else analyze(slug)
            head.append(markdown_report(data))
        except ValueError as exc:
            head.append(f"Unable to complete the automated checklist: {exc}.")
    elif category == "free":
        head.append("Please include a full public repository link such as `https://github.com/OWNER/REPO` in the form.")
    else:
        head.append("A public GitHub repository is optional for service inquiries. No automated repository-readiness check was performed. For enterprise evidence reviews, describe only a public or synthetic acceptance failure; any nonpublic scope must be agreed separately via an approved channel.")
    if category == "service":
        chosen = form_value(issue.get("body", ""), "What service do you want?")
        preferred = form_value(body, "Preferred next step")
        if preferred == "Help integrating the free Buyer Gate":
            head += [
                "",
                "### Free Buyer Gate integration help",
                "Use the open-source tool without paying. No invoice, order or payment is requested.",
                "[Buyer Gate documentation](https://github.com/aymanaseriai-cell/agent-economy-os-2047/tree/main/buyer-gate) and [synthetic delivery rehearsal](https://github.com/aymanaseriai-cell/agent-economy-os-2047/blob/main/docs/STARTER_DELIVERY_REHEARSAL.md).",
                "Which public or synthetic check would you like to configure? Please do not share private repositories or credentials.",
            ]
        elif chosen == "Evaluate agent handoff evidence and buyer acceptance (enterprise audit)":
            head += [
                "",
                "### Evidence failure-mode audit — enterprise scope (non-binding)",
                "The indicative **USD $750** pilot scope covers ONE agreed AI-agent workflow, a synthetic negative-case test matrix, and a reproducible evidence-gap report. This is NOT an invoice, automatic subscription, accepted order, customer certification, or guaranteed date. Any contract and lawful invoicing/payment channel require explicit separate agreement.",
                "[Review the testable scope and limitations](https://github.com/aymanaseriai-cell/agent-economy-os-2047/blob/main/docs/ENTERPRISE_EVIDENCE_PILOT.md).",
                "**One qualification question:** What exactly must a buyer verify before accepting this agent's output?",
            ]
        elif chosen in ("Configure automated agent-evidence integrity checks",
                        "Starter: buyer-pinned output evidence, indicative 49 USD (public/synthetic only)"):
            head += [
                "",
                "### Starter Buyer Gate integration (non-binding)",
                "The indicative **USD $49** scope covers one public repository, one workflow and up to three buyer-approved technical checks. The underlying open-source tool remains free. This is NOT an invoice, accepted order or payment request.",
                "[Review the starter scope](https://github.com/aymanaseriai-cell/agent-economy-os-2047/blob/main/docs/STARTER_INTEGRATION_OFFER.md) and [try the synthetic delivery rehearsal](https://github.com/aymanaseriai-cell/agent-economy-os-2047/blob/main/docs/STARTER_DELIVERY_REHEARSAL.md).",
                "Which observable failure should your independently pinned policy reject? Share only public or synthetic details. Paid work requires separate lawful contracting, invoicing and payment arrangements.",
            ]
        else:
            head += ["", "### Custom integration request", "The indicative *starting* price is **USD $49** for a narrowly scoped, publicly shareable repository integration review. This is **not** an invoice or accepted order. Scope, delivery, payment details and any private access must be agreed separately with the project owner."]
    else:
        head += ["", "### Want help implementing the missing items?", "For a scoped integration quote, open the [service-request form](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/new?template=service-request.yml). No payment is taken automatically."]
    head += ["", "**Privacy reminder:** GitHub Issues are public. Never post credentials, private source code, financial information, or personal data here."]
    return "\n".join(head)


def github_api(path, token, method="GET", payload=None):
    if not path.startswith("/") or "//" in path:
        raise ValueError("Invalid GitHub request path")
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = Request("https://api.github.com" + path, data=data, method=method, headers={
        "Accept": "application/vnd.github+json", "Content-Type": "application/json",
        "Authorization": "Bearer " + token, "User-Agent": "agent-economy-issue-router/1.0",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with urlopen(req, timeout=15) as response:
        return json.load(response)


def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    issue = event.get("issue") or {}
    response = build_response(issue)
    if not response:
        print("Not an audit or service request; nothing to do.")
        return 0
    repo = os.environ["GITHUB_REPOSITORY"]
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("Invalid GITHUB_REPOSITORY")
    issue_number = issue["number"]
    token = os.environ["GITHUB_TOKEN"]
    base = f"/repos/{repo}/issues/{issue_number}/comments"
    # Idempotence: update our own prior bot response when issue is reopened.
    comments = github_api(base + "?per_page=100", token)
    for comment in comments:
        author = (comment.get("user") or {}).get("login", "")
        if author == "github-actions[bot]" and MARKER in (comment.get("body") or ""):
            github_api(f"/repos/{repo}/issues/comments/{comment['id']}", token, "PATCH", {"body": response})
            print(f"Updated bot comment on issue #{issue_number}")
            return 0
    github_api(base, token, "POST", {"body": response})
    print(f"Posted automatic reply on issue #{issue_number}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (HTTPError, OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"Issue router failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
