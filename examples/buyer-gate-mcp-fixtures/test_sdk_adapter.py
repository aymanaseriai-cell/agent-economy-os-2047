"""Actual official SDK client/server interoperability over local stdio only."""
import importlib.metadata
import sys
import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from adapter import CASES, review

SCRIPT = Path(__file__).with_name("sdk_adapter.py")
@asynccontextmanager
async def local_session():
    params = StdioServerParameters(command=sys.executable, args=["-B", str(SCRIPT)])
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            init = await session.initialize()
            yield session, init

class SDKTests(unittest.IsolatedAsyncioTestCase):
    async def test_initialize_and_list(self):
        self.assertEqual("1.29.0", importlib.metadata.version("mcp"))
        async with local_session() as (session, init):
            self.assertEqual("aeonomy-buyer-gate-review", init.serverInfo.name)
            self.assertIsNotNone(init.capabilities.tools)
            self.assertIsNone(init.capabilities.resources)
            result = await session.list_tools()
            self.assertEqual(["review_fixture"], [t.name for t in result.tools])
            schema = result.tools[0].inputSchema
            self.assertEqual(list(CASES), schema["properties"]["case_id"]["enum"])
            self.assertFalse(schema["additionalProperties"])
    async def test_public_fixture(self):
        async with local_session() as (session, _):
            result = await session.call_tool("review_fixture", {"case_id":"public_example"})
            self.assertFalse(result.isError)
            self.assertEqual(review("public_example"), result.structuredContent)
            self.assertTrue(result.structuredContent["local_policy_pass"])
    async def test_all_three_negative_controls(self):
        async with local_session() as (session, _):
            for case in CASES[1:]:
                with self.subTest(case=case):
                    result=await session.call_tool("review_fixture",{"case_id":case})
                    self.assertFalse(result.isError)
                    self.assertEqual(review(case),result.structuredContent)
                    self.assertFalse(result.structuredContent["local_policy_pass"])
    async def test_authority_flags(self):
        async with local_session() as (session, _):
            for case in CASES:
                result=await session.call_tool("review_fixture",{"case_id":case})
                for key in ("buyer_identity_verified","buyer_authority_verified","independent_acceptance","purchase_authorized","payment_confirmed","production_verified"):
                    self.assertIs(result.structuredContent[key],False)
    async def test_invalid_case(self):
        async with local_session() as (session, _):
            result=await session.call_tool("review_fixture",{"case_id":"not-a-fixture"})
            self.assertTrue(result.isError)
    async def test_extra_args_rejected(self):
        async with local_session() as (session, _):
            result=await session.call_tool("review_fixture",{"case_id":"public_example","other":"ignored?"})
            self.assertTrue(result.isError)
    async def test_missing_or_wrong_type(self):
        async with local_session() as (session, _):
            for arguments in ({},{"case_id":4}):
                result=await session.call_tool("review_fixture",arguments)
                self.assertTrue(result.isError)
    async def test_unknown_tool_rejected(self):
        async with local_session() as (session, _):
            result=await session.call_tool("unknown",{})
            self.assertTrue(result.isError)
if __name__=="__main__": unittest.main()
