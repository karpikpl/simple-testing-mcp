import unittest

from fastmcp import Client
from fastmcp.exceptions import ToolError

from app import mcp


class McpToolsTest(unittest.IsolatedAsyncioTestCase):
    async def test_lists_all_tools(self) -> None:
        async with Client(mcp) as client:
            tools = await client.list_tools()

        self.assertEqual(
            {tool.name for tool in tools},
            {"hello", "add", "think", "thinkWithProgress"},
        )

    async def test_hello_and_add(self) -> None:
        async with Client(mcp) as client:
            hello_result = await client.call_tool("hello", {"name": "MCP"})
            add_result = await client.call_tool("add", {"a": 2, "b": 3})

        self.assertEqual(hello_result.content[0].text, "Hello, MCP!")
        self.assertEqual(add_result.content[0].text, "Result: 5")

    async def test_think_completes_after_zero_seconds(self) -> None:
        async with Client(mcp) as client:
            result = await client.call_tool("think", {"seconds": 0})

        self.assertEqual(
            result.content[0].text,
            "Finished thinking after 0 seconds.",
        )

    async def test_think_rejects_invalid_seconds(self) -> None:
        async with Client(mcp) as client:
            with self.assertRaises(ToolError):
                await client.call_tool("think", {"seconds": -1})

    async def test_think_with_progress_reports_completion(self) -> None:
        updates: list[tuple[float, float | None, str | None]] = []

        async def record_progress(
            progress: float,
            total: float | None,
            message: str | None,
        ) -> None:
            updates.append((progress, total, message))

        async with Client(mcp, progress_handler=record_progress) as client:
            result = await client.call_tool("thinkWithProgress", {"seconds": 0})

        self.assertEqual(updates, [(100.0, 100.0, "100% complete")])
        self.assertEqual(
            result.content[0].text,
            "Finished thinking after 0 seconds.",
        )


if __name__ == "__main__":
    unittest.main()
