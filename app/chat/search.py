"""Web search. Ordinary search pages answer programs with a captcha (DuckDuckGo) or with random links (Bing), so first come
two services made for AI programs, open to everyone without a key: Exa and Parallel. The pages stay as a reserve, and what
they return is checked: links that have nothing to do with the query never reach the model."""
import base64
import json
import re
import uuid
from urllib.parse import parse_qs, unquote, urlparse

import httpx
from bs4 import BeautifulSoup

EXA = "https://mcp.exa.ai/mcp"
PARALLEL = "https://search.parallel.ai/mcp"
SNIPPET = 700  # characters per result


class Refused(Exception):
    """The engine does not want to answer now: a limit, a captcha or an error."""


async def _mcp(c, url, tool, args):
    """One call of a tool on an MCP server over HTTP."""
    headers = {"Accept": "application/json, text/event-stream", "User-Agent": "Efia"}

    async def call(body):
        r = await c.post(url, json={"jsonrpc": "2.0", **body}, headers=headers)
        if r.status_code >= 400:
            raise Refused(f"HTTP {r.status_code}")
        return r
    hello = await call({"id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "Efia", "version": "1"}}})
    if sid := hello.headers.get("mcp-session-id"):
        headers["mcp-session-id"] = sid
    r = await call({"id": 2, "method": "tools/call", "params": {"name": tool, "arguments": args}})
    for line in [x[5:] for x in r.text.splitlines() if x.startswith("data:")] or [r.text]:
        d = json.loads(line)
        if d.get("id") == 2:
            res = d.get("result") or {}
            text = "\n".join(x.get("text", "") for x in res.get("content", []) if x.get("type") == "text")
            if d.get("error") or res.get("isError"):
                raise Refused((text or str(d.get("error")))[:200])
            return text
    raise Refused("no answer")


def _short(text):
    text = re.sub(r"\s+", " ", re.sub(r"[#*|]+|-{3,}|!?\[\s*\]\([^)]*\)", " ", text)).strip()
    return text if len(text) <= SNIPPET else text[:SNIPPET].rsplit(" ", 1)[0] + "…"


def parse_exa(text):
    out = []
    for part in re.split(r"(?m)^(?=Title: )", text):
        m = re.match(r"Title: (.*)\nURL: (\S+)\n(?:Published: (.*)\n)?(?:Author: .*\n)?(?:(?:Highlights|Text):\s*)?([\s\S]*)", part)
        if m:
            when = "" if (m[3] or "N/A") == "N/A" else m[3][:10] + ". "
            out.append((m[1].strip(), m[2], when + _short(m[4])))
    return out


async def exa(c, query, n):
    return parse_exa(await _mcp(c, EXA, "web_search_exa", {"query": query, "numResults": n}))


def parse_parallel(text):
    out = []
    for x in json.loads(text).get("results", []):
        when = (x.get("publish_date") or "")[:10]
        out.append((x.get("title") or x["url"], x["url"], (when + ". " if when else "") + _short(" ".join(x.get("excerpts") or []))))
    return out


async def parallel(c, query, n):
    return parse_parallel(await _mcp(c, PARALLEL, "web_search", {
        "objective": query, "search_queries": [query[:200]], "session_id": uuid.uuid4().hex}))[:n]


async def duckduckgo(c, query, n):
    r = await c.post("https://html.duckduckgo.com/html/", data={"q": query})
    if r.status_code != 200:
        raise Refused(f"HTTP {r.status_code}")
    items = []
    for res in BeautifulSoup(r.text, "html.parser").select(".result"):
        a = res.select_one("a.result__a")
        if not a:
            continue
        href = a.get("href", "")
        if "uddg=" in href:
            href = unquote(parse_qs(urlparse(href).query).get("uddg", [href])[0])
        if "duckduckgo.com/y.js" in href:  # ads
            continue
        sn = res.select_one(".result__snippet")
        items.append((a.get_text(" ", strip=True), href, sn.get_text(" ", strip=True) if sn else ""))
    return about(query, items)[:n]


def _bing_url(href):
    # bing.com/ck/a?...&u=a1<base64url> -> real URL
    if "bing.com/ck/" in href:
        u = parse_qs(urlparse(href).query).get("u", [""])[0]
        if u.startswith("a1"):
            b = u[2:] + "=" * (-len(u[2:]) % 4)
            try:
                return base64.urlsafe_b64decode(b).decode("utf-8")
            except Exception:
                pass
    return href


async def bing(c, query, n):
    r = await c.get("https://www.bing.com/search", params={"q": query, "count": max(n, 10)})
    items = []
    for li in BeautifulSoup(r.text, "html.parser").select("li.b_algo"):
        a = li.select_one("h2 a")
        if not a:
            continue
        sn = li.select_one(".b_caption p") or li.select_one("p")
        items.append((a.get_text(" ", strip=True), _bing_url(a.get("href", "")), sn.get_text(" ", strip=True) if sn else ""))
    return about(query, items)[:n]


def _stems(text):
    return {w[:5] for w in re.findall(r"\w+", text.casefold()) if len(w) > 2 or w.isdigit()}


def about(query, items):
    """Only the results that share at least half of the words with the query."""
    want = _stems(query)
    return [x for x in items if len(want & _stems(f"{x[0]} {unquote(x[1])} {x[2]}")) * 2 >= len(want)] if want else items


ENGINES = [exa, parallel, duckduckgo, bing]


async def search(client, query, n):
    """client: () -> httpx.AsyncClient. Returns (results, the last connection error, did anybody answer)."""
    err, answered = None, False
    for engine in ENGINES:
        try:
            async with client() as c:
                items = await engine(c, query, n)
            answered = answered or engine in (exa, parallel)
            if items:
                return items, None, True
        except (httpx.ProxyError, httpx.ConnectError, httpx.ConnectTimeout) as e:
            err = e
        except Exception as e:
            print(f"search: {engine.__name__}: {type(e).__name__} {e}"[:200], flush=True)
    return [], err, answered
