"""Tests for the MCP-to-LangChain tool loader, with a fake MCP session."""

import asyncio
from types import SimpleNamespace
from typing import Any

from mcp_tools import load_mcp_tools, make_langchain_tool, result_text


class FakeSession:
    """Stand-in for an initialized MCP client session."""

    def __init__(self) -> None:
        """Start with no recorded calls."""
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def list_tools(self) -> Any:
        """Return one tool with a schema, as an MCP server would.

        Returns
        -------
        Any
            An object with a ``tools`` list.
        """
        tool = SimpleNamespace(
            name="hello",
            description="Greet someone.",
            input_schema={
                "type": "object",
                "properties": {"nome": {"type": "string"}},
                "required": ["nome"],
            },
        )
        return SimpleNamespace(tools=[tool])

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        """Record the call and return a text result.

        Parameters
        ----------
        name : str
            The tool called.
        arguments : dict[str, Any]
            The arguments sent.

        Returns
        -------
        Any
            A result with one text block.
        """
        self.calls.append((name, arguments))
        block = SimpleNamespace(type="text", text=f"Hello, {arguments['nome']}!")
        return SimpleNamespace(content=[block], is_error=False)


def test_tools_keep_the_mcp_name_description_and_schema():
    tools = asyncio.run(load_mcp_tools(FakeSession()))

    assert [tool.name for tool in tools] == ["hello"]
    assert tools[0].description == "Greet someone."
    assert tools[0].args_schema["required"] == ["nome"]


def test_calling_the_tool_goes_through_the_session():
    session = FakeSession()
    tool = make_langchain_tool(session, asyncio.run(session.list_tools()).tools[0])

    answer = asyncio.run(tool.ainvoke({"nome": "Maria"}))

    assert answer == "Hello, Maria!"
    assert session.calls == [("hello", {"nome": "Maria"})]


def test_error_results_are_marked_for_the_model():
    result = SimpleNamespace(
        content=[SimpleNamespace(type="text", text="unknown name")],
        is_error=True,
    )

    assert result_text(result) == "Error: unknown name"


def test_non_text_blocks_are_ignored():
    result = SimpleNamespace(
        content=[SimpleNamespace(type="image", text=None), SimpleNamespace(type="text", text="ok")],
        is_error=False,
    )

    assert result_text(result) == "ok"
