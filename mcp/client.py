import asyncio

from mcp_tools import load_mcp_tools, open_session

MCP_URL = "http://127.0.0.1:8000/mcp"


async def main():
    async with open_session(MCP_URL) as session:
        tools = await load_mcp_tools(session)
        for tool in tools:
            print(tool.name, "-", tool.description)
            print("  schema:", tool.args_schema)


if __name__ == "__main__":
    asyncio.run(main())
