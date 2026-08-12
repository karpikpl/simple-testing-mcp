import asyncio
import math
import os
from typing import Annotated

from fastmcp import Context, FastMCP
from pydantic import Field
from starlette.requests import Request
from starlette.responses import JSONResponse

READ_ONLY_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": False,
}
Seconds = Annotated[
    float,
    Field(
        ge=0,
        allow_inf_nan=False,
        description="How many seconds to wait before completing.",
    ),
]

mcp = FastMCP(
    name="simple-testing-mcp",
    version="0.1.0",
    instructions="Provides sample tools for greetings, arithmetic, and timed waits.",
    strict_input_validation=True,
)


@mcp.tool(annotations=READ_ONLY_ANNOTATIONS)
def hello(name: str) -> str:
    """Return a greeting for the supplied name."""
    return f"Hello, {name}!"


@mcp.tool(annotations=READ_ONLY_ANNOTATIONS)
def add(a: int | float, b: int | float) -> str:
    """Add two numbers."""
    return f"Result: {a + b}"


@mcp.tool(
    annotations=READ_ONLY_ANNOTATIONS,
    task=True,
    output_schema=None,
)
async def think(seconds: Seconds) -> str:
    """Wait for the requested duration, optionally as an MCP background task."""
    await asyncio.sleep(seconds)
    return f"Finished thinking after {seconds:g} seconds."


@mcp.tool(
    name="thinkSync",
    annotations=READ_ONLY_ANNOTATIONS,
)
async def think_sync(seconds: Seconds) -> str:
    """Wait synchronously without advertising MCP task support."""
    await asyncio.sleep(seconds)
    return f"Finished thinking after {seconds:g} seconds."


@mcp.tool(
    name="thinkWithProgress",
    annotations=READ_ONLY_ANNOTATIONS,
    task=True,
    output_schema=None,
)
async def think_with_progress(
    seconds: Seconds,
    ctx: Context,
) -> str:
    """Wait while reporting percentage progress, optionally as a background task."""
    loop = asyncio.get_running_loop()
    start = loop.time()
    # Limit updates to ten per second and 100 overall to avoid flooding clients.
    update_count = max(1, min(100, math.ceil(seconds * 10)))

    for update in range(1, update_count + 1):
        target = start + seconds * update / update_count
        await asyncio.sleep(max(0, target - loop.time()))
        percent = round(update * 100 / update_count)
        await ctx.report_progress(
            progress=percent,
            total=100,
            message=f"{percent}% complete",
        )

    return f"Finished thinking after {seconds:g} seconds."


@mcp.custom_route("/health", methods=["GET"])
async def health(_: Request) -> JSONResponse:
    return JSONResponse({"status": "ok"})


app = mcp.http_app()


if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8080)),
    )
