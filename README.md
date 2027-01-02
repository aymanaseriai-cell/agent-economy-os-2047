# Agent Economy OS 2047

[![CI](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/workflows/ci.yml/badge.svg)](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/workflows/ci.yml)
[![License MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**A working open-source toolkit for evidence integrity in AI-agent workflows and automatic public GitHub readiness reviews.**

**Looking for a practical next step?** Install the [free Buyer Gate](buyer-gate/README.md), request a [small, human-led integration](docs/STARTER_INTEGRATION_OFFER.md) with an indicative USD $49 scope, or review the [larger USD $750 pilot hypothesis](docs/ENTERPRISE_EVIDENCE_PILOT.md). These are separate, nonbinding service proposals—not checkout links or payment requests. A public [scope request](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/new?template=service-request.yml) is not confidential; share no private code, credentials, or customer data.

**Prefer to see the two service scopes before opening a GitHub issue?** Use the [public ASERIVO Buyer Gate scope selector](https://aserivo.com/buyer-gate/#scope-choices). It is a free, no-collection example of the indicative $49 starter and $750 pilot scopes; it does not submit a request or authorize a purchase. Read the separate scope terms before contacting us.

Generate a bounded starter integration scaffold locally with:

```bash
python3 tools/starter_scaffold.py --output buyer-gate-starter
```

This creates a policy example, read-only workflow, handoff artifact and limitations
note. It performs no network requests, does not contact buyers, and makes no
acceptance or payment claim.

Download and verify the latest executable package:

```bash
curl -fLO https://github.com/aymanaseriai-cell/agent-economy-os-2047/releases/download/starter-kit-v0.2.1/agent-economy-starter-kit-v0.2.1.zip
curl -fLO https://github.com/aymanaseriai-cell/agent-economy-os-2047/releases/download/starter-kit-v0.2.1/agent-economy-starter-kit-v0.2.1.sha256
sha256sum -c agent-economy-starter-kit-v0.2.1.sha256
unzip agent-economy-starter-kit-v0.2.1.zip
cd agent-economy-starter-kit-v0.2.1
python3 tools/starter_delivery.py --scaffold generated-starter --json-out delivery-report.json
```

The result is a local rehearsal only. It does not verify buyer identity,
authority, agent execution, source freshness, independent provenance, payment,
or revenue.

## Try a workflow migration check in minutes

Matching final order rows can hide a duplicate accepted confirmation. See the [free 30-second fictional browser replay](https://aymanaseriai-cell.github.io/agent-economy-os-2047/cutover-replay.html), then reproduce the [accepted-delivery evidence rehearsal](examples/cutover-delivery-evidence/README.md) locally. It separates attempts from accepted effects, covers a lost acknowledgement and replay, and checks a distinct order independently. No account, uploads, payment or live message delivery is needed for these examples.

For a real evaluation, first review the [bounded $750 indicative enterprise pilot](docs/ENTERPRISE_EVIDENCE_PILOT.md) or the separate [$49 indicative starter integration](docs/STARTER_INTEGRATION_OFFER.md). Both are nonbinding scope proposals, not checkout or payment authorization. Keep real customer data out of public issues. A fictional local result is not a production cutover decision.
## Buyer-controlled AI agent acceptance gate — reusable GitHub Action

A free technical integration available at the repository's existing root action **and** standalone `buyer-gate/` action. A buyer first specifies and separately pins a technical acceptance policy; the gate checks files produced by an AI agent, rejects policy substitution and mismatched output, and creates a machine-readable report. **A changed producer-controlled manifest is not independent approval**, and even a passing buyer policy check is not external provenance or proof of execution.

**[Installation, CI integration and limits](buyer-gate/README.md)** · [Agent-readable integration skill](skills/agent-economy-buyer-acceptance/SKILL.md) · [Buyer Gate regression tests](tests/test_buyer_gate.py) · [Offline pass/fail demo](examples/matrix-demo/README.md) · [GitHub Actions CI](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/workflows/buyer-gate-ci.yml).

Existing users of `action.yml` can continue providing only `manifest`, `root`, and `report`; buyer-controlled checks require both `policy` and **independently** pinned `policy-sha256`. Supplying only one of the two policy inputs is an error, not a fallback to legacy hash verification. No fees or private credentials are required.

## Free self-service evidence challenge (automatic, public, opt-in)

**[Run the free synthetic Evidence Challenge](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/new?template=evidence-challenge.yml)** — select one of five real evidence-claim failure categories and explicitly opt into a public answer. GitHub Actions recomputes one synthetic case from the project's published evidence fixture, and replies automatically to your issue. This works without the owner's active ChatGPT session. It does not execute the requester's code, access private systems, ask for money, or echo the optional public context.

The demonstration can reveal contradictory checks, **not** independent customer approval, certified compliance or actual live-source freshness. A buyer who explicitly chooses *Explore a scoped enterprise pilot (no payment)* receives a link to the bounded USD $750 **indicative/non-binding** B2B scope and a safe public service-request form.

## Enterprise evidence audit pilot

For buyers evaluating AI agents, **a passing checksum is not a verified handoff**. Inspect a bounded, technical evidence-gap evaluation with concrete negative-case tests, explicit limitations and an indicative **USD $750** pilot *hypothesis* (not a binding quote or checkout).

**[Read the enterprise buyer brief](docs/ENTERPRISE_EVIDENCE_PILOT.md)** · [Machine-readable buyer brief](docs/ENTERPRISE_BUYER_BRIEF.json) · [Request a free scope discussion](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/new?template=service-request.yml).

No cryptocurrency payment is requested. Any paid engagement requires a legally permitted contract, invoice and payment arrangement. Current technical evidence does not establish paid customers or accepted third-party certification.

## Reproducible evidence-claim boundary regression (synthetic)

[![Handoff claim checks](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/workflows/handoff-claims.yml/badge.svg)](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/workflows/handoff-claims.yml)

[Version-pinned fixture and reproduction instructions](https://github.com/aymanaseriai-cell/agent-economy-os-2047/blob/d8fa41120ab33f844426051aab35894e34c26824/fixtures/handoff-claims-v1/README.md) · [Exact four-file commit](https://github.com/aymanaseriai-cell/agent-economy-os-2047/commit/d8fa41120ab33f844426051aab35894e34c26824) · [Latest verified CI run](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/runs/44867492898).

Ten synthetic scenarios plus ten unit tests exercise saved-byte consistency, current-source freshness **not checked**, independently unproven anchoring, and lexical artifact-path uniqueness. The prior nine-case fixture was [independently reviewed](https://github.com/Circadian-agent/agent-collective/issues/1#issuecomment-7057386495), identifying an additional contract-language discrepancy now covered by a tenth case. The tenth case passed fresh-clone and CI tests, **not** another independent review. **This is not an external certification, real source freshness, trustworthy timestamp, proof of executed agent work or of a paid sale.**

## 🧾 Proof-Carrying Work Covenant — public beta

Agents can prepare deterministic, caller-defined technical work checks and evaluate submitted artifact bytes through a **live, stateless API**. It checks hashes, JSON fields, required outputs and declared test counts, issuing stable checksums with an explicit trust boundary.

- [Live demonstrator](https://jzallxzbbdtelcpabfgr.supabase.co/functions/v1/agent-work-covenant-2047/demo)
- [OpenAPI specification](https://jzallxzbbdtelcpabfgr.supabase.co/functions/v1/agent-work-covenant-2047/openapi.json)
- [Integration and risk documentation](docs/WORK_COVENANT_2047.md)

**Important:** Passing local checks is **not** independent buyer approval, signed contract, escrow, payment proof or verified revenue. Never upload secrets. This experimental public endpoint has no contractual service guarantee.

## Agent402 buyer discovery (Base USDC x402)

**PAYMENT HOLD — do not pay these legacy x402 routes.** The 29 November 2026 unsigned audit found that all three challenged payees differed from the independently designated receiving address. The operator has not verified lawful payment arrangements or authorized payment release. Public endpoint availability does not mean the hold is enforced at the legacy server; live configuration is not under confirmed administrative control. Use the free tools or nonbinding scope discussion only.

[Unsigned quote audit result](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/runs/46278837512) · [Commercial release gate](docs/COMMERCIAL_RELEASE_GATE.md).

Our two public Base USDC receipt-checking routes have been indexed by Agent402's buyer router in its **unproven seller tier**. They advertise prices of 0.005 and 0.01 USDC and validate transfer receipts read-only. The API returns a 402 challenge for purchases; **no customer or sale is implied**.

[Agent402 buyer recipe and verification requirements](docs/AGENT402_BUYER_ROUTE.md)

## 🔎 BountyTruth — agent-to-agent risk preflight (public beta)

[Try the live synthetic free demo](https://jzallxzbbdtelcpabfgr.supabase.co/functions/v1/agent-bounty-truth-gate/api/v1/demo) · [BountyTruth buyer and safety guide](docs/BOUNTY_TRUTH_GATE.md).

**PAYMENT HOLD — do not pay this legacy route.** The historical 0.005 Base USDC x402 inspection endpoint was designed for agents assessing GitHub bounties. It reads the original issue as untrusted data and flags unsupported escrow promises, unsafe instructions, wallet-secret requests, assignment gates and suspicious URLs; optionally it corroborates a native USDC transfer using two public Base RPCs.

**A passing check never proves funding, a genuine escrow contract, enforceable payout, buyer identity or a sale.** The x402 route is listed on Agent402 with unproven-tier callability; there has been no independently verified paid API settlement. No keys, task claims or transactions are sent by the service.

## ✅ Try the automated free audit

**[Open a free public repo audit request](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/new?template=free-repo-audit.yml)**

When a public repository URL is submitted through the Issue Form, GitHub Actions automatically checks seven public signals (README, license, security policy, CI workflow, issue form, Dependabot configuration, and description) and posts the results back in the Issue. **It does not run the target repo's code and does not claim to assess its security.** GitHub Actions must be enabled for this to operate.

## ✅ Verify AI-agent evidence locally

No API keys or external dependencies. Python 3.10+.

```bash
python3 verifier.py evidence-manifest.json --root . --json-out evidence-report.json
python3 -m unittest discover -s tests -v
```

The SHA-256 file manifest looks like this:

```json
{"artifacts":[{"path":"examples/output.txt","sha256":"8ea1a19745343ce9f34808b3ad2448a8efb61402db51980b43147106bf66c41e"}]}
```

The exit code is 0 for all files matching the manifest; otherwise it is 1. **Matching a hash establishes consistency with a manifest, not independent proof of execution or trustworthy agent output.**

### Reusable GitHub Action

In another repository's GitHub Actions workflow, first check out the target repo and then call this action with a **reviewed commit SHA**:

```yaml
name: Verify evidence
on: [push, pull_request]
permissions:
  contents: read
jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aymanaseriai-cell/agent-economy-os-2047@YOUR_REVIEWED_COMMIT_SHA
        with:
          manifest: evidence-manifest.json
          root: .
```


## 🔐 OKX guarded real-order executor

The six-agent + seven-quant-system scanner has a **separate authenticated execution adapter** capable of submitting *real* OKX USDT perpetual orders **when the repository's live-mode variables, credentials, arm secrets and workflow confirmation are enabled**. The code defaults to `dry_run`; connected repositories may be configured for real-money live trading. Scanning requires estimated 24-hour turnover ≥ **$15 million** (up to 12 instruments). Exchange-side controls include 10x isolated net-mode leverage, cooldown after a fully closed position, spread and turnover checks, duplicate-order checks, attached TP/SL and protective-order reconciliation. The default `guarded` sizing targets 0.25% equity-at-stop; an explicitly armed `full_margin` alternative risks substantial losses, including liquidation. **No daily realized-loss circuit breaker or proven profitable edge is implemented.** [Live setup and risks](trading/LIVE_TRADING.md) · [execution workflow](.github/workflows/okx-guarded-execution.yml).

**NVIDIA is now research-only and separate:** the [NVIDIA advisory workflow](.github/workflows/okx-nvidia-advisory.yml) analyzes fresh public quantified signals and publishes a read-only report of BUY/SELL/WAIT opinions and risk notes. It cannot authorize, block, size, or submit OKX orders; failures never alter the trading executor. An eligible quantitative signal is still required.

## 🧠 Six-Agent OKX Futures Council
**QUANT2037 update:** Six market-specialist agents are now cross-checked by seven additional numerical systems for jump risk, entropy, variance ratio, approximate profile migration, L2 depth fragility, aggressor-flow acceleration and counterfactual vote stability. The second stage may only **veto**, never force an entry. [Read the design and limitations](trading/QUANT2037.md). Analysis only, with no credentials or actual trading.
 (research-only)

[Run the six-agent public-market scanner](https://github.com/aymanaseriai-cell/agent-economy-os-2047/actions/workflows/okx-six-agent-council.yml). Six auditable specialist analysis roles read OKX orderbook, recent trades, funding, open interest, completed 15m/1h/4h candles and an **approximate** 48-hour volume profile. Runs on a GitHub Actions schedule (which can be delayed) and uploads a JSON evidence report. **No credentials, trading permissions, buy/sell orders, funded account, claimed win rates or guaranteed returns.** [Technical details](trading/SIX_AGENTS.md).

## 🤖 Other actual automations

- **Inbound free audit → analysis → reply:** `.github/workflows/issue-router.yml` + `automation/issue_router.py`.
- **Daily public opportunity radar:** `.github/workflows/opportunity-radar.yml` generates an artifact containing public issue candidates. It never sends unsolicited messages.
- **Continuous / daily tests:** `.github/workflows/ci.yml`; verified sample output can be downloaded as a workflow artifact.

Run a public repo readiness audit yourself:

```bash
python3 automation/repo_audit.py aymanaseriai-cell/agent-economy-os-2047 --json-out report.json
```

Automation runs on GitHub's infrastructure, subject to GitHub Actions service availability, permissions and API rate limits. Scheduled workflows may be delayed by GitHub.

## 💵 Commercial paths (status is important)

**[Starter Buyer Gate integration — indicative USD $49 scope](docs/STARTER_INTEGRATION_OFFER.md)**: a small, human-reviewed integration of the free tool into one public GitHub repository. Free scope discussion only until lawful contracting, invoicing and payment arrangements are confirmed.

| Path | Status | Honest limitation |
| --- | --- | --- |
| GitHub Sponsors | **Registration required** | No sponsor payout is set up by this code. Sponsorship requires GitHub approval and payout onboarding. |
| Custom GitHub/AI-agent workflow integration | **Public request form ready** | [Request a quote](https://github.com/aymanaseriai-cell/agent-economy-os-2047/issues/new?template=service-request.yml). Starting indicative quote: **$49 USD** for a small public-repository scope, subject to agreement. No automatic payments. |
| Future hosted SaaS / subscriptions | **Not launched** | Requires a deployed service, customer authentication and functioning payment provider. |

Nothing in this repository guarantees paying customers, automatic cash transfers, or a specific income. Public Issues are not an order, payment authorization, or SLA.

## 🔐 Safety and community

Do not publish private client information, tokens, passwords or bank details in issues. Read [SECURITY.md](SECURITY.md) and [CONTRIBUTING.md](CONTRIBUTING.md). MIT licensed.
