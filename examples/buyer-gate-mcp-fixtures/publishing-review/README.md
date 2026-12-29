# Trusted Publishing — review only

This directory contains an **inert review draft**. It is not located under `.github/workflows`, cannot dispatch, and does not grant access or publish anything. The exact source candidate is commit `e6d491f4dd6c66f3002c2dd1887abf2df9eba28f`. The verified local console wheel is a separate artifact; reproducibility on GitHub's runner has not been established.

Proposed pending publisher settings: PyPI project `aeonomy-buyer-gate-fixtures`, GitHub owner `aymanaseriai-cell`, repository `agent-economy-os-2047`, workflow filename `pypi-review-release.yml`, environment `pypi`. No pending publisher, environment protection, production workflow, release, or registry submission is claimed by this draft.

To proceed, the owner must separately approve the pending publisher and a protected environment with an applicable manual approval gate; approve the reviewed workflow in its real `.github/workflows` location via a normal PR and CI; run the manual build-only preview from the default branch; inspect the actual tested wheel digest; separately authorize the release with that exact digest and version. Do not bypass branch, environment or PyPI checks. If any required owner-controlled protection is unavailable, stop. The release step is intentionally disabled by default and only the publishing job can request an OIDC token. No long-lived API token is needed. The GitHub runner has not executed this draft.

Official references: https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/ and https://docs.pypi.org/trusted-publishers/security-model/ . Action references are exact commits resolved from their official release tags; actual runtime and artifact digest verification remain separate checks.
