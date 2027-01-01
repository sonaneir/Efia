"""Built-in tools: web search, page fetch, files, shell."""
import asyncio
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

from . import search
from .skills import OFFICIAL
from ..config import SKILLS

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


PROXY_DOWN = ("Error: the proxy is unavailable ({e}). The request was not sent directly so that the user's IP stays hidden. "
              "The user can check the proxy in Settings → Tools or turn it off.")
MAX_PAGE = 8 * 2**20  # bytes: enough for any page, and a link to a huge file won't fill the memory


def proxy_of(s):
    """Normalized proxy URL from settings, or None. socks5h:// and socks5:// both resolve DNS on the proxy side."""
    p = (s.get("proxy") or "").strip()
    if not p:
        return None
    if p.lower() == "tor":  # built-in Tor (app/system/tor.py)
        from ..system import tor
        return tor.fresh_url()
    if "://" not in p:
        p = "http://" + p
    return p.replace("socks5h://", "socks5://", 1)


async def tor_wait(s, timeout=90):
    """With built-in Tor: start it if needed and wait until it is connected. Returns an error text or ''."""
    if (s.get("proxy") or "").strip().lower() != "tor":
        return ""
    from ..system import tor
    tor.start()
    end = asyncio.get_running_loop().time() + timeout
    while not tor.ready():
        st = tor.status()
        if st["state"] == "error":
            return "ОШИБКА: встроенный Tor не подключился: " + st["message"] + " Запрос не отправлен напрямую."
        if asyncio.get_running_loop().time() > end:
            return f"ОШИБКА: Tor ещё подключается ({st['progress']}%). Запрос не отправлен напрямую, попробуйте чуть позже."
        await asyncio.sleep(0.5)
    return ""


def web_client(s, timeout=20):
    """HTTP client for everything that leaves the computer for the open web.
    With a proxy: all traffic (and DNS, for SOCKS) goes through it, system proxy env is ignored,
    no cookies are kept between calls, headers look like an ordinary browser."""
    proxy = proxy_of(s)
    headers = {"User-Agent": UA}
    if proxy:
        headers |= {"Accept-Language": "en-US,en;q=0.9", "Accept": "text/html,application/xhtml+xml,*/*;q=0.8", "DNT": "1"}
    return httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers=headers, proxy=proxy,
                             trust_env=not proxy)


def today():
    return f"{time.strftime('%A')}, {int(time.strftime('%d'))} {time.strftime('%B %Y')}"


def schema(name):
    """With the date in the search itself: models otherwise write the last year they remember into the query."""
    sc = SCHEMAS[name]
    if name != "web_search":
        return sc
    f = sc["function"]
    return {**sc, "function": {**f, "description": f["description"] + f" Today is {today()}. For fresh information write the year "
                               f"{time.strftime('%Y')} in the query or no year at all; an earlier year only if the user asks about it."}}


def _fn(name, desc, props, required=()):
    return {"type": "function", "function": {
        "name": name, "description": desc,
        "parameters": {"type": "object", "properties": props, "required": list(required)}}}


SCHEMAS = {
    "web_search": _fn("web_search", "Search the web. Returns titles, links and excerpts of pages.",
                      {"query": {"type": "string", "description": "what to find, in plain words with the names, versions, places and dates that matter"}, "max_results": {"type": "integer", "description": "default 6"}},
                      ["query"]),
    "fetch_url": _fn("fetch_url", "Download a web page and return its main text (raw text for non-HTML).",
                     {"url": {"type": "string"}}, ["url"]),
    "list_dir": _fn("list_dir", "List files in a folder (relative to the workspace, or an absolute path).",
                    {"path": {"type": "string", "description": "default '.'"}}),
    "read_file": _fn("read_file", "Read a text file. A long file is cut: read on with offset.",
                     {"path": {"type": "string"}, "offset": {"type": "integer", "description": "character to start from, default 0"}}, ["path"]),
    "write_file": _fn("write_file", "Create or overwrite a text file in the workspace.",
                      {"path": {"type": "string"}, "content": {"type": "string"}}, ["path", "content"]),
    "run_command": _fn("run_command", f"Run a {'PowerShell' if sys.platform == 'win32' else 'sh'} command in the workspace. Timeout 120 s.",
                       {"command": {"type": "string"}}, ["command"]),
}


# ------------------------------------------------------------------ web
async def _tor_error(s):
    """The same as tor_wait, in English: this one is read by the model."""
    if await tor_wait(s):
        return ("Error: the built-in Tor is not connected yet. The request was not sent directly so that the user's IP stays hidden. "
                "Tell the user to try again a little later or to check Settings → Tools.")
    return ""


async def web_search(s, query, max_results=6):
    max_results = int(max_results or 6)
    if err := await _tor_error(s):
        return err
    n = max(1, min(max_results, 10))
    if s.get("searxng_url"):
        async with web_client(s, 20) as c:
            r = await c.get(s["searxng_url"].rstrip("/") + "/search", params={"q": query, "format": "json"})
            r.raise_for_status()
            items = [(x.get("title", ""), x.get("url", ""), x.get("content", "")) for x in r.json().get("results", [])[:n]]
    else:
        # a new client, and with Tor a new way out, for every engine
        items, err, answered = await search.search(lambda: web_client(s, 25), str(query).strip(), n)
        if not items and err is not None and proxy_of(s):
            return PROXY_DOWN.format(e=type(err).__name__)
        if not items and not answered:
            return "Error: no search service answers right now. Do not guess the facts: tell the user that the search did not work."
    if not items:
        return "Nothing found. Try other words."
    return f"Today is {today()}.\n\n" + "\n\n".join(f"{i}. {t}\n{u}\n{sn}" for i, (t, u, sn) in enumerate(items, 1))


async def _get(c, url):
    """GET that stops at MAX_PAGE."""
    async with c.stream("GET", url) as r:
        body = b""
        async for part in r.aiter_bytes():
            body += part
            if len(body) > MAX_PAGE:
                break
        headers = [(k, v) for k, v in r.headers.items() if k.lower() not in ("content-encoding", "content-length", "transfer-encoding")]
        return httpx.Response(r.status_code, headers=headers, content=body, request=r.request)


async def fetch_url(s, url):
    url = str(url).strip()
    if "://" not in url:
        url = "https://" + url
    if err := await _tor_error(s):
        return err
    try:
        async with web_client(s, 30) as c:
            r = await _get(c, url)
    except (httpx.ProxyError, httpx.ConnectError, httpx.ConnectTimeout) as e:
        if proxy_of(s):
            return PROXY_DOWN.format(e=type(e).__name__)
        raise
    ctype = r.headers.get("content-type", "")
    head = f"URL: {r.url}\nHTTP {r.status_code}\n\n"
    if "html" not in ctype:
        if ctype.startswith(("text/", "application/json", "application/xml")):
            return head + r.text
        return head + f"(binary content: {ctype}, {len(r.content)} bytes)"
    soup = BeautifulSoup(r.text, "html.parser")
    for t in soup(["script", "style", "noscript", "svg", "nav", "footer", "header", "aside", "form", "iframe"]):
        t.decompose()
    title = soup.title.get_text(strip=True) if soup.title else ""
    main = soup.find("article") or soup.find("main") or soup.body or soup
    text = main.get_text("\n", strip=True)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return head + f"# {title}\n\n{text}"


# ------------------------------------------------------------------ files
def _resolve(s, path, write=False):
    ws = Path(s["workspace"]).resolve()
    ws.mkdir(parents=True, exist_ok=True)
    p = Path(path or ".")
    p = (p if p.is_absolute() else ws / p).resolve()
    if s.get("allow_outside_workspace"):
        return p
    roots = [ws] if write else [ws, SKILLS.resolve(), OFFICIAL]
    if not any(p == r or r in p.parents for r in roots):
        raise PermissionError(f"The settings do not allow paths outside the workspace: {p}")
    return p


async def list_dir(s, path="."):
    p = _resolve(s, path)
    rows = []
    for e in sorted(p.iterdir(), key=lambda e: (not e.is_dir(), e.name.lower()))[:500]:
        rows.append(f"{'[DIR] ' if e.is_dir() else ''}{e.name}" + ("" if e.is_dir() else f"  ({e.stat().st_size} B)"))
    return f"{p}\n" + ("\n".join(rows) or "(empty)")


async def read_file(s, path, offset=0):
    b = _resolve(s, path).read_bytes()
    if b"\0" in b[:4096] and not b.startswith((b"\xff\xfe", b"\xfe\xff")):
        return f"(not a text file, {len(b)} bytes)"
    text = b.decode("utf-16" if b.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig", errors="replace").replace("\r\n", "\n")
    offset, limit = max(0, int(offset or 0)), int(s["tool_result_max_chars"]) - 200
    part = text[offset:offset + limit]
    rest = len(text) - offset - len(part)
    return part + (f"\n\n[{rest} more characters, continue with offset={offset + len(part)}]" if rest > 0 else "")


async def write_file(s, path, content):
    p = _resolve(s, path, write=True)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, "utf-8")
    return f"Wrote {len(content)} characters to {p}"


def _kill_tree(proc):
    """The shell and everything it started."""
    try:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        pass


async def run_command(s, command):
    ws = Path(s["workspace"])
    ws.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        args = ["powershell", "-NoProfile", "-NonInteractive", "-Command", command]
    else:
        args = ["/bin/sh", "-c", command]
    proc = await asyncio.create_subprocess_exec(
        *args, cwd=ws, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        **({"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {"start_new_session": True}))
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), 120)
    except asyncio.TimeoutError:
        _kill_tree(proc)
        return "Timeout 120 s, the process was stopped."
    except asyncio.CancelledError:  # the user pressed stop: the command must stop too
        _kill_tree(proc)
        raise
    return f"exit code {proc.returncode}\n" + out.decode("utf-8", errors="replace")


FUNCS = {f.__name__: f for f in (web_search, fetch_url, list_dir, read_file, write_file, run_command)}
