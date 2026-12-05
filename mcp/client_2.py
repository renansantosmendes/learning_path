import asyncio

from deepagents import create_deep_agent
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from mcp_tools import load_mcp_tools, open_session

load_dotenv()

MCP_URL = "http://127.0.0.1:8000/mcp"


async def main():
    async with open_session(MCP_URL) as session:
        tools = await load_mcp_tools(session)
        print([t.name for t in tools])

        model = ChatOpenAI(
            model="gpt-4.1-mini",
            temperature=0
            )

        agent = create_deep_agent(
            model=model,
            tools=tools,
            system_prompt="Quando pedirem uma saudação, use a ferramenta saudacao.",
        )

        result = await agent.ainvoke(
            {"messages": [{"role": "user", "content": "Cumprimente a Maria"}]}
        )
        print(result["messages"][-1].content)
        print(result["messages"])


asyncio.run(main())
