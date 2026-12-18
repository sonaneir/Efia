"""MCP client manager. Config format is the same as Claude Desktop's:

{"mcpServers": {
   "filesystem": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem", "C:/x"]},
   "remote":     {"url": "http://localhost:8000/mcp", "headers": {"Authorization": "Bearer ..."}},
   "off":        {"command": "...", "disabled": true}
}}
"""
import asyncio
import os
import re
from contextlib import AsyncExitStack

from .config import load_mcp_config


def _err(e: BaseException) -> str:
    # unwrap anyio ExceptionGroups into something readable
    while isinstance(e, BaseExceptionGroup) and e.exceptions:
        e = e.exceptions[0]
    return f"{type(e).__name__}: {e}"


def _safe(s):
    return re.sub(r"[^a-zA-Z0-9_-]", "_", s)


def _a(obj, snake, camel, default=None):
    """Field access that works with both MCP SDK 1.x (camelCase) and 2.x (snake_case)."""
    v = getattr(obj, snake, None)
    return v if v is not None else getattr(obj, camel, default)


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

    async def _run(self):
        try:
            async with AsyncExitStack() as st:
                if self.cfg.get("url"):
                    streams = await st.enter_async_context(_http_transport(self.cfg["url"], self.cfg.get("headers")))
                    read, write = streams[0], streams[1]
                else:
                    from mcp import StdioServerParameters  # lazy: ~0.4 s off app start
                    from mcp.client.stdio import stdio_client
                    params = StdioServerParameters(
                        command=self.cfg["command"], args=self.cfg.get("args", []),
                        env={**os.environ, **self.cfg.get("env", {})}, cwd=self.cfg.get("cwd"))
                    read, write = await st.enter_async_context(stdio_client(params))
                from mcp import ClientSession
                session = await st.enter_async_context(ClientSession(read, write))
                await session.initialize()
                self.tools = (await session.list_tools()).tools
                self.session, self.status = session, "connected"
                self._ready.set()
                await self._stop.wait()
        except Exception as e:
            self.status, self.error = "error", _err(e)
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

    async def call(self, tool, args):
        if not self.session:
            return f"MCP-сервер {self.name} не подключён ({self.error or self.status})"
        res = await self.session.call_tool(tool, args)
        parts = []
        for c in res.content:
            t = getattr(c, "type", "")
            if t == "text":
                parts.append(c.text)
            elif t == "image":
                parts.append(f"[изображение {_a(c, 'mime_type', 'mimeType')}, {len(c.data)} base64-символов]")
            elif t == "resource":
                r = c.resource
                parts.append(getattr(r, "text", None) or f"[ресурс {r.uri}]")
            else:
                parts.append(str(c))
        structured = _a(res, "structured_content", "structuredContent")
        if structured and not parts:
            parts.append(str(structured))
        out = "\n".join(parts) or "(пустой ответ)"
        return ("ОШИБКА: " + out) if _a(res, "is_error", "isError", False) else out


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
        out = []
        for s in self.servers.values():
            if s.status != "connected":
                continue
            for t in s.tools:
                exposed = _safe(f"{s.name}__{t.name}")[:64]
                out.append((exposed, {"type": "function", "function": {
                    "name": exposed,
                    "description": f"[MCP {s.name}] {t.description or ''}"[:1024],
                    "parameters": _a(t, "input_schema", "inputSchema") or {"type": "object", "properties": {}}}},
                    s, t.name))
        return out

    def status(self):
        return [{"name": s.name, "status": s.status, "error": s.error,
                 "tools": [t.name for t in s.tools]} for s in self.servers.values()]


manager = MCPManager()
