"""Tiny example MCP server (stdio). Hook it up in Settings → MCP:

{"mcpServers": {"demo": {"command": "C:/Users/<you>/AppData/Local/LocalMind/venv/Scripts/python.exe",
                         "args": ["<path-to>/examples/demo_mcp_server.py"]}}}
"""
import random

try:  # MCP SDK 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # 1.x
    from mcp.server.fastmcp import FastMCP as _Server

mcp = _Server("demo")


@mcp.tool()
def roll_dice(sides: int = 6, count: int = 1) -> str:
    """Бросить кости: count костей по sides граней."""
    rolls = [random.randint(1, sides) for _ in range(count)]
    return f"{rolls} (сумма {sum(rolls)})"


@mcp.tool()
def word_count(text: str) -> int:
    """Посчитать количество слов в тексте."""
    return len(text.split())


if __name__ == "__main__":
    mcp.run()
