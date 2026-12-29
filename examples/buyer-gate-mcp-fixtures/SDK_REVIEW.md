# Review-only SDK wrapper
Uses installed MCP Python SDK 1.29.0's low-level Server, list_tools, call_tool(validate_input=True), stdio_server and create_initialization_options. Only official SDK local stdio client interoperability is tested; no remote endpoint, model invocation, security certification, live buyer, checkout or deployment. The wrapper imports the original reviewed fixture logic without changes and checks both public fixture Git-blob digests. No arbitrary evidence/path, data collection, external calls, credential operations or commands exposed as tools.
 
Run local tests with Python 3:
 
    python3 -B -m unittest -v test_adapter.py test_sdk_adapter.py
 
The earlier protocol subset stays available as adapter.py. sdk_adapter.py is a separate wrapper, not a release or registry listing. The test uses an SDK client launching the fixed local wrapper over stdio; it does not test third-party MCP tools, remote deployment, registry acceptance, or any agent model.
