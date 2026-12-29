"""Official SDK stdio wrapper for the fixed fictional Buyer Gate review."""
import asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types
from .fixture_logic import CASES, TOOL, POLICY_TEXT, REPORT_TEXT, SOURCES, verify_fixture, review

server = Server("aeonomy-buyer-gate-review", version="0.0.1")

@server.list_tools()
async def list_tools():
    return [types.Tool.model_validate(TOOL)]

@server.call_tool(validate_input=True)
async def call_tool(name, arguments):
    # Explicit guard applies independently of SDK input validation.
    if name != TOOL["name"] or not isinstance(arguments, dict) or set(arguments) != {"case_id"} or type(arguments["case_id"]) is not str or arguments["case_id"] not in CASES:
        raise ValueError("Only the named tool and enumerated fictional case are accepted")
    return review(arguments["case_id"])

async def main():
    if not (
        verify_fixture(POLICY_TEXT, SOURCES["policy"]["git_blob"])
        and verify_fixture(REPORT_TEXT, SOURCES["report"]["git_blob"])
    ):
        raise SystemExit("Bundled fixture hash mismatch")
    async with stdio_server() as (reader, writer):
        await server.run(reader, writer, server.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
