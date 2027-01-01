"""MCP client manager. Config format is the same as Claude Desktop's:

{"mcpServers": {
   "filesystem": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem", "C:/x"]},
   "remote":     {"url": "http://localhost:8000/mcp", "headers": {"Authorization": "Bearer ..."}},
   "off":        {"command": "...", "disabled": true},
   "mine":       {"command": "efia-python", "args": ["mine.py"]}
}}

"efia-python" is Efia's own Python (it has the MCP library), started in data/mcp-servers: servers written in
Settings → MCP keep working after the folder is moved.
"""
import asyncio
import os
import re
import sys
from contextlib import AsyncExitStack

from ..config import MCP_SERVERS, ROOT, load_mcp_config, save_mcp_config, write_text


def _err(e: BaseException) -> str:
    # unwrap anyio ExceptionGroups into something readable
    while isinstance(e, BaseExceptionGroup) and e.exceptions:
        e = e.exceptions[0]
    if isinstance(e, FileNotFoundError):  # the system's own text comes in the system's language
        return "программа не найдена: проверьте команду"
    return f"{type(e).__name__}: {e}"


def _safe(s):
    return re.sub(r"[^a-zA-Z0-9_-]", "_", s)


def _a(obj, snake, camel, default=None):
    """Field access that works with both MCP SDK 1.x (camelCase) and 2.x (snake_case)."""
    v = getattr(obj, snake, None)
    return v if v is not None else getattr(obj, camel, default)


def own_python():
    """python.exe of Efia's environment: the app itself runs under Efia.exe, which has no console streams."""
    p = ROOT / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    return str(p) if p.exists() else sys.executable


TEMPLATE = '''"""My MCP server. Every function with @mcp.tool() is a tool the model can call.

The description in quotes tells the model when to use it; the types tell it what to send.
"""
try:
    from mcp.server.mcpserver import MCPServer
except ImportError:
    from mcp.server.fastmcp import FastMCP as MCPServer

mcp = MCPServer("NAME")


@mcp.tool()
def add(a: float, b: float) -> float:
    """Add two numbers."""
    return a + b


if __name__ == "__main__":
    mcp.run()
'''


def code_path(name):
    """The file of a server written in Efia, or None when the server is somebody else's."""
    c = load_mcp_config()["mcpServers"].get(name) or {}
    args = c.get("args") or []
    p = MCP_SERVERS / str(args[0]) if c.get("command") == "efia-python" and args else None
    return p if p and p.parent == MCP_SERVERS and p.suffix == ".py" else None


def create_own(name):
    """A new server from the template, ready to run."""
    name = re.sub(r"[^a-zA-Z0-9_-]+", "-", name.strip()).strip("-")
    if not name:
        raise ValueError("Имя: латинские буквы, цифры и дефис")
    cfg = load_mcp_config()
    if cfg.get("error"):
        raise ValueError(cfg["error"])
    if name in cfg["mcpServers"] or (MCP_SERVERS / f"{name}.py").exists():
        raise ValueError(f"Сервер «{name}» уже есть")
    MCP_SERVERS.mkdir(parents=True, exist_ok=True)
    write_text(MCP_SERVERS / f"{name}.py", TEMPLATE.replace("NAME", name))
    cfg["mcpServers"][name] = {"command": "efia-python", "args": [f"{name}.py"]}
    save_mcp_config(cfg)
    return name


def _http_transport(url, headers):
    try:  # SDK 2.x
        from mcp.client.streamable_http import create_mcp_http_client, streamable_http_client
        return streamable_http_client(url, http_client=create_mcp_http_client(headers=headers))
    except ImportError:  # SDK 1.x
        from mcp.client.streamable_http import streamablehttp_client
        return streamablehttp_client(url, headers=headers)


class Server:
    def __init__(self, name, cfg):
        self.name, self.cfg = name, cfg
        self.status, self.error, self.tools = "starting", None, []
        self.session = None
        self._stop = asyncio.Event()
        self._ready = asyncio.Event()
        self._task = None

    async def start(self):
        self._task = asyncio.create_task(self._run())
        try:
            await asyncio.wait_for(self._ready.wait(), 90)
        except asyncio.TimeoutError:
            self.status, self.error = "error", "таймаут подключения (90 c)"
            self._task.cancel()

    async def _run(self):
        try:
            async with AsyncExitStack() as st:
                if self.cfg.get("url"):
                    streams = await st.enter_async_context(_http_transport(self.cfg["url"], self.cfg.get("headers")))
                    read, write = streams[0], streams[1]
                else:
                    from mcp import StdioServerParameters  # lazy: ~0.4 s off app start
                    from mcp.client.stdio import stdio_client
                    own = self.cfg["command"] == "efia-python"
                    params = StdioServerParameters(
                        command=own_python() if own else self.cfg["command"], args=[str(a) for a in self.cfg.get("args") or []],
                        env={**os.environ, **{k: str(v) for k, v in (self.cfg.get("env") or {}).items()}},
                        cwd=self.cfg.get("cwd") or (str(MCP_SERVERS) if own else None))
                    read, write = await st.enter_async_context(stdio_client(params))
                from mcp import ClientSession
                session = await st.enter_async_context(ClientSession(read, write))
                await session.initialize()
                page = await session.list_tools()
                self.tools = list(page.tools)
                from mcp.types import PaginatedRequestParams
                while cur := _a(page, "next_cursor", "nextCursor"):  # long lists come in pages
                    page = await session.list_tools(params=PaginatedRequestParams(cursor=cur))
                    self.tools += page.tools
                self.session, self.status = session, "connected"
                self._ready.set()
                await self._stop.wait()
        except Exception as e:
            self.status, self.error = "error", _err(e)
            if "onnection closed" in self.error and not self.cfg.get("url"):
                self.error = "программа сразу закрылась: проверьте команду или код сервера"
        finally:
            self.session = None
            if self.status == "connected":
                self.status = "stopped"
            self._ready.set()

    async def stop(self):
        self._stop.set()
        if self._task:
            try:
                await asyncio.wait_for(self._task, 10)
            except Exception:
                self._task.cancel()

    async def _alive(self):
        if not self.session:
            return False
        try:
            await asyncio.wait_for(self.session.send_ping(), 5)
            return True
        except asyncio.TimeoutError:
            return True  # busy, not dead
        except Exception as e:
            return "closed" not in str(e).lower() and type(e).__name__ not in ("ClosedResourceError", "BrokenResourceError")

    async def call(self, tool, args):
        if not await self._alive():  # the server crashed or was restarted: start it again
            await self.stop()
            self.status, self.error = "starting", None
            self._stop, self._ready = asyncio.Event(), asyncio.Event()
            await self.start()
        if not self.session:
            return f"Error: the MCP server {self.name} is not connected ({self.status})."
        try:
            res = await asyncio.wait_for(self.session.call_tool(tool, args), 600)
        except asyncio.TimeoutError:
            return f"Error: the MCP server {self.name} did not answer in 10 minutes."
        parts = []
        for c in res.content:
            t = getattr(c, "type", "")
            if t == "text":
                parts.append(c.text)
            elif t == "image":
                parts.append(f"[image {_a(c, 'mime_type', 'mimeType')}, {len(c.data)} base64 characters]")
            elif t == "resource":
                r = c.resource
                parts.append(getattr(r, "text", None) or f"[resource {r.uri}]")
            else:
                parts.append(str(c))
        structured = _a(res, "structured_content", "structuredContent")
        if structured and not parts:
            parts.append(str(structured))
        out = "\n".join(parts) or "(empty answer)"
        return ("Error: " + out) if _a(res, "is_error", "isError", False) else out


class MCPManager:
    def __init__(self):
        self.servers: dict[str, Server] = {}
        self.lock = asyncio.Lock()

    async def reload(self):
        async with self.lock:
            for s in self.servers.values():
                await s.stop()
            self.servers = {}
            cfg = load_mcp_config().get("mcpServers", {})
            for name, c in cfg.items():
                if c.get("disabled"):
                    continue
                self.servers[name] = Server(name, c)
            if self.servers:  # import the MCP library off the event loop, so the UI stays responsive
                import importlib
                await asyncio.to_thread(importlib.import_module, "mcp.client.stdio")
            await asyncio.gather(*(s.start() for s in self.servers.values()))

    async def shutdown(self):
        for s in self.servers.values():
            await s.stop()

    def tool_schemas(self):
        """Returns [(exposed_name, schema, server, original_tool_name)]."""
        out, taken = [], set()
        for s in self.servers.values():
            if s.status != "connected":
                continue
            for t in s.tools:
                exposed = _safe(f"{s.name}__{t.name}")[:64]
                n = 2
                while exposed in taken:  # names in other alphabets or very long ones may end up the same
                    exposed = f"{exposed[:60]}_{n}"
                    n += 1
                taken.add(exposed)
                out.append((exposed, {"type": "function", "function": {
                    "name": exposed,
                    "description": f"[MCP {s.name}] {t.description or ''}"[:1024],
                    "parameters": _a(t, "input_schema", "inputSchema") or {"type": "object", "properties": {}}}},
                    s, t.name))
        return out

    def status(self):
        """Every server from the config, switched off ones too."""
        out = []
        for name, c in load_mcp_config()["mcpServers"].items():
            s = self.servers.get(name)
            out.append({"name": name, "status": s.status if s else "off", "error": s.error if s else None,
                        "tools": [{"name": t.name, "description": (t.description or "").strip()[:300]} for t in s.tools] if s and s.session else [],
                        "where": c.get("url") or " ".join([str(c.get("command", "")), *map(str, c.get("args") or [])]),
                        "own": bool(code_path(name)), "disabled": bool(c.get("disabled"))})
        return out


manager = MCPManager()
