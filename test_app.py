import asyncio
import unittest

from fastmcp import Client
from fastmcp.client.tasks import ToolTask
from fastmcp.exceptions import ToolError

from app import mcp


class McpToolsTest(unittest.IsolatedAsyncioTestCase):
    async def test_lists_all_tools(self) -> None:
        async with Client(mcp) as client:
            tools = await client.list_tools()

        self.assertEqual(
            {tool.name for tool in tools},
            {"hello", "add", "think", "thinkSync", "thinkWithProgress"},
        )
        wait_tools = {tool.name: tool for tool in tools if tool.name.startswith("think")}
        self.assertEqual(wait_tools["think"].execution.taskSupport, "optional")
        self.assertIsNone(wait_tools["thinkSync"].execution)
        self.assertEqual(
            wait_tools["thinkWithProgress"].execution.taskSupport,
            "optional",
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

    async def test_think_sync_completes_without_task_support(self) -> None:
        async with Client(mcp) as client:
            result = await client.call_tool("thinkSync", {"seconds": 0})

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

        async with Client(
            mcp,
            progress_handler=record_progress,
        ) as client:
            result = await client.call_tool("thinkWithProgress", {"seconds": 0})

        self.assertEqual(updates[-1], (100.0, 100.0, "100% complete"))
        self.assertEqual(
            result.content[0].text,
            "Finished thinking after 0 seconds.",
        )

    async def test_think_can_run_as_background_task(self) -> None:
        async with Client(mcp) as client:
            task = await client.call_tool(
                "think",
                {"seconds": 0},
                task=True,
            )
            self.assertIsInstance(task, ToolTask)
            status = await task.status()
            result = await task.result()

        self.assertTrue(task.task_id)
        self.assertFalse(task.returned_immediately)
        self.assertIn(status.status, {"working", "completed"})
        self.assertEqual(
            result.meta["io.modelcontextprotocol/related-task"]["taskId"],
            task.task_id,
        )
        self.assertEqual(
            result.content[0].text,
            "Finished thinking after 0 seconds.",
        )

    async def test_task_progress_reaches_completion(self) -> None:
        async with Client(mcp) as client:
            task = await client.call_tool(
                "thinkWithProgress",
                {"seconds": 0.5},
                task=True,
            )
            self.assertIsInstance(task, ToolTask)
            working_status = await task.wait(state="working", timeout=2)
            for _ in range(20):
                if working_status.statusMessage:
                    break
                await asyncio.sleep(0.05)
                working_status = await task.status()
            result = await task.result()
            status = await task.status()

        self.assertRegex(working_status.statusMessage or "", r"^\d+% complete$")
        self.assertEqual(status.status, "completed")
        self.assertEqual(
            result.meta["io.modelcontextprotocol/related-task"]["taskId"],
            task.task_id,
        )
        self.assertEqual(
            result.content[0].text,
            "Finished thinking after 0.5 seconds.",
        )


if __name__ == "__main__":
    unittest.main()
