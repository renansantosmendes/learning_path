"""Load the tools of an MCP server as LangChain tools.

This module replaces langchain-mcp-adapters. It uses the official ``mcp``
client (version 2.x, the one ``fastmcp`` 4.x requires): one session per
server, a list of the server's tools, and one LangChain ``StructuredTool``
per MCP tool, with the MCP input schema.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, Optional

import httpx2
from langchain_core.tools import StructuredTool
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


@asynccontextmanager
async def open_session(
    url: str,
    headers: Optional[dict[str, str]] = None,
) -> AsyncIterator[ClientSession]:
    """Open an initialized MCP session over streamable HTTP.

    Parameters
    ----------
    url : str
        The MCP endpoint, such as ``http://127.0.0.1:8000/mcp``.
    headers : Optional[dict[str, str]]
        Extra HTTP headers sent with every request, such as credentials.

    Yields
    ------
    ClientSession
        A session that is ready to list and call tools.
    """
    async with httpx2.AsyncClient(headers=headers or {}) as http_client:
        async with streamable_http_client(url, http_client=http_client) as streams:
            read, write = streams[0], streams[1]
            async with ClientSession(read, write) as session:
                await session.initialize()
                yield session


def result_text(result: Any) -> str:
    """Return the text of an MCP tool result.

    Parameters
    ----------
    result : Any
        The ``CallToolResult`` returned by the MCP session.

    Returns
    -------
    str
        The text blocks joined by new lines. Errors are prefixed with
        ``Error:`` so the model can see that the call failed.
    """
    texts = [block.text for block in result.content if getattr(block, "type", "") == "text"]
    text = "\n".join(texts)
    return f"Error: {text}" if result.is_error else text


def make_langchain_tool(session: ClientSession, tool: Any) -> StructuredTool:
    """Wrap one MCP tool as a LangChain tool.

    Parameters
    ----------
    session : ClientSession
        The session the tool is called through.
    tool : Any
        The MCP tool description, with name, description and input_schema.

    Returns
    -------
    StructuredTool
        A tool with the MCP name, description and input schema.
    """

    async def call_tool(**arguments: Any) -> str:
        """Call the MCP tool with the arguments the model chose.

        Parameters
        ----------
        **arguments : Any
            The arguments of the tool, as the model sent them.

        Returns
        -------
        str
            The text of the result.
        """
        result = await session.call_tool(tool.name, arguments)
        return result_text(result)

    return StructuredTool(
        name=tool.name,
        description=tool.description or "",
        args_schema=tool.input_schema,
        coroutine=call_tool,
    )


async def load_mcp_tools(session: ClientSession) -> list[StructuredTool]:
    """List the tools of an MCP server as LangChain tools.

    Parameters
    ----------
    session : ClientSession
        An initialized MCP session.

    Returns
    -------
    list[StructuredTool]
        One LangChain tool for each tool the server exposes.
    """
    listed = await session.list_tools()
    return [make_langchain_tool(session, tool) for tool in listed.tools]
