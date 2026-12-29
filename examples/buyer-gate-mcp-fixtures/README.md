# AEONOMY Buyer Gate fictional MCP review adapter (local draft)
Not a registry-ready or production integration. Implements a narrow standard-library MCP JSON-RPC stdio 2025-06-18 subset: initialize, initialized notification, ping, tools/list and tools/call. Other methods are rejected. No live-client SDK interoperability, current registry eligibility, MCP conformance suite, or external use is verified. No resources, arbitrary file reads, shell execution, external network, credentials, payment or buyer actions. All tool data is fixed in memory. Only the exact case enum is accepted. Source fixture Git blob digests are verified before starting. The three negative controls are synthetic mutations of the public sample. A pass means only the three bundled policy checks passed; never acceptance, authorization or payment.
 
Run: python3 -B -m unittest -v test_adapter.py
Start local stdio: python3 -B adapter.py
Public sources: https://github.com/aymanaseriai-cell/buyer-gate/blob/main/examples/buyer-gate/policy.json (blob d1e5bf7206417781ed49af39265d07651869d78d) and https://github.com/aymanaseriai-cell/buyer-gate/blob/main/examples/buyer-gate/deliverables/report.json (blob 0928cdfbac396c7d9f8c5676065803a6b08ad793). Protocol references https://modelcontextprotocol.io/specification/2025-06-18/basic/transports and https://modelcontextprotocol.io/specification/2025-06-18/server/tools.

