from fastmcp import FastMCP

mcp = FastMCP('my-server')

@mcp.tool
def hello(nome: str) -> str:
    return f"Hello, {nome}!"

if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8000
        )