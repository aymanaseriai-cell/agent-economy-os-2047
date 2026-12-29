# AEONOMY Buyer Gate Fixtures — manual local setup
This is a fictional evidence-review example, version 0.0.1, licensed under MIT. It provides exactly one local MCP stdio tool, review_fixture, with four bundled fictional cases. It is not a hosted service and has not been published to PyPI or admitted to the MCP Registry.

<!-- mcp-name: io.github.aymanaseriai-cell/buyer-gate-fixtures -->

## Inspect the exact source before installing
The reviewed source for this manual setup is the public GitHub snapshot at commit e6d491f4dd6c66f3002c2dd1887abf2df9eba28f:
https://github.com/aymanaseriai-cell/agent-economy-os-2047/tree/e6d491f4dd6c66f3002c2dd1887abf2df9eba28f/examples/buyer-gate-mcp-fixtures/package-review

Open and inspect the project files, including pyproject.toml (aeonomy-buyer-gate-fixtures 0.0.1; mcp==1.29.0), LICENSE, and the source package. Download the exact GitHub archive:
https://github.com/aymanaseriai-cell/agent-economy-os-2047/archive/e6d491f4dd6c66f3002c2dd1887abf2df9eba28f.zip

Extract the archive and navigate to its examples/buyer-gate-mcp-fixtures/package-review folder. Use Python 3.12, which was verified for the local review. In a new virtual environment:

    python3 -m venv .venv
    .venv/bin/python -m pip install .

On Windows, use the equivalent virtual environment interpreter path .venv\Scripts\python.exe. This is an install from the local source directory, not a PyPI installation of the AEONOMY package. Pip may obtain the pinned official MCP SDK 1.29.0 and required build dependencies via the normal package index; inspect dependencies before installation. The review itself built and installed from exact retrieved source bytes using already available SDK/build dependencies and no network dependency download. The GitHub archive extraction and normal online dependency installation are instructions, not separately tested routes.

## Run with an MCP stdio client
Use the absolute path to the virtual environment Python interpreter as the command and these arguments:

    -m aeonomy_buyer_gate_fixtures

Alternatively, the installed console entry point is aeonomy-buyer-gate-fixtures. Configure the MCP client to launch it over stdio according to that client's official setup instructions. No endpoint URL, access token, account or API credential is needed by the local fixture server.

List tools; only review_fixture should be listed. It accepts exactly one case_id selected from public_example, missing_report, wrong_status, or missing_notes. The public_example passes the bundled synthetic checks; each other case fails at least one check. A pass is not independent acceptance, real delivery, verified authority, purchase, payment or production verification.

No arbitrary paths, uploads, private data, network actions, model calls, payment or checkout actions are exposed by this tool. The source verifies the bundled public fixture Git blob digests before starting. Keep all evaluation data fictional.
