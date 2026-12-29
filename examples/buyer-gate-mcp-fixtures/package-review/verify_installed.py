"""Run only after installing the candidate wheel into disposable venv."""
import asyncio, importlib.metadata, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from aeonomy_buyer_gate_fixtures import fixture_logic as f
from pathlib import Path

async def main():
    assert importlib.metadata.version("aeonomy-buyer-gate-fixtures") == "0.0.1"
    assert importlib.metadata.version("mcp") == "1.29.0"
    assert Path(f.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    print("INSTALLED IMPORT PASS")
    console = Path(sys.executable).parent / "aeonomy-buyer-gate-fixtures"
    assert console.is_file()
    assert tuple(importlib.metadata.entry_points(group="console_scripts", name="aeonomy-buyer-gate-fixtures"))[0].value == "aeonomy_buyer_gate_fixtures.cli:run"
    print("INSTALLED CONSOLE ENTRY POINT PASS")
    params=StdioServerParameters(command=str(console),args=[])
    async with stdio_client(params) as (reader,writer):
        async with ClientSession(reader,writer) as session:
            init=await session.initialize()
            assert init.serverInfo.name=="aeonomy-buyer-gate-review"
            result=await session.list_tools()
            assert len(result.tools)==1 and result.tools[0].name=="review_fixture"
            for case in f.CASES:
                response=await session.call_tool("review_fixture",{"case_id":case})
                assert not response.isError
                assert response.structuredContent==f.review(case)
                assert response.structuredContent["local_policy_pass"] == (case=="public_example")
                assert all(response.structuredContent[key] is False for key in ["buyer_identity_verified","buyer_authority_verified","independent_acceptance","purchase_authorized","payment_confirmed","production_verified"])
            for invalid in ({},{"case_id":"not-bundled"},{"case_id":"public_example","extra":True}):
                response=await session.call_tool("review_fixture",invalid)
                assert response.isError
            print("STDIO PASS: initialization, listing, 4 case calls, 3 invalid calls")
asyncio.run(main())
