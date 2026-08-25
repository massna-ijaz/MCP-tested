"""Quick test that discovers and calls the Python MCP tools without using Groq."""

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> None:
    base_dir = Path(__file__).resolve().parent
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(base_dir / "mcp_server.py")],
        cwd=str(base_dir),
    )
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            listed = await session.list_tools()
            result = await session.call_tool("calculate", {"expression": "25 * 4 + 10"})
            print("Tools:", ", ".join(tool.name for tool in listed.tools))
            print("Tool result:", result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
