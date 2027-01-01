"""Which models the installed Ollama can run, and whether a newer version would help.

Every Ollama release names the llama.cpp version inside it, and llama.cpp lists all model formats it knows. So Efia can
tell in advance: this model runs, this one needs a newer Ollama, this one is not supported by any version yet.
"""
import json
import re
import time

import httpx

from ..config import DATA, load_settings

FILE = DATA / "ollama_formats.json"
RELEASE = "https://github.com/ollama/ollama/releases/latest"  # redirects to the newest version
PIN = "https://raw.githubusercontent.com/ollama/ollama/v{v}/LLAMA_CPP_VERSION"
ARCHS = "https://raw.githubusercontent.com/ggml-org/llama.cpp/{v}/src/llama-arch.cpp"
_latest = {"t": 0, "v": None}
_failed = {}  # version -> when its list could not be read: not asked again for a while


def number(v):
    return tuple(int(x) for x in re.findall(r"\d+", (v or "").split("-")[0])[:3])


async def installed(s=None):
    """Version of the running Ollama, or None."""
    try:
        async with httpx.AsyncClient(timeout=3) as c:
            r = await c.get((s or load_settings())["base_url"].rstrip("/").removesuffix("/v1") + "/api/version")
            r.raise_for_status()
            return r.json()["version"]
    except Exception:
        return None


async def _get(url, s):
    """Goes through the proxy or Tor when they are on."""
    from ..chat.builtin_tools import tor_wait, web_client
    if await tor_wait(s):
        raise RuntimeError("no connection")
    async with web_client(s, timeout=15) as c:
        r = await c.get(url)
        r.raise_for_status()
        return str(r.url), r.text


async def latest(s=None):
    """Newest released version of Ollama, or None when GitHub cannot be reached."""
    if time.time() - _latest["t"] > (3600 if _latest["v"] else 60):
        try:
            m = re.search(r"/tag/v(\d+\.\d+\.\d+)$", (await _get(RELEASE, s or load_settings()))[0])
            _latest["v"] = m.group(1) if m else None
        except Exception:
            pass
        _latest["t"] = time.time()
    return _latest["v"]


def parse_archs(text):
    found = set(re.findall(r'\{\s*LLM_ARCH_\w+\s*,\s*"([^"(]+)"\s*\}', text))
    return found if len(found) > 50 else None  # the file looks different now: better to know nothing than to guess


async def formats(version, s=None):
    """Model formats this version of Ollama can run, or None when unknown."""
    if not version:
        return None
    try:
        cache = json.loads(FILE.read_text("utf-8"))
    except Exception:
        cache = {}
    if version in cache:
        return set(cache[version])
    if time.time() - _failed.get(version, 0) < 600:
        return None
    try:
        s = s or load_settings()
        pin = (await _get(PIN.format(v=version), s))[1].strip()
        found = parse_archs((await _get(ARCHS.format(v=pin), s))[1]) if re.fullmatch(r"[\w.-]{3,60}", pin) else None
    except Exception:
        found = None
    if not found:
        _failed[version] = time.time()
        return None
    cache[version] = sorted(found)
    FILE.write_text(json.dumps({v: cache[v] for v in sorted(cache, key=number)[-4:]}), "utf-8")
    return found


async def check(arch="", s=None):
    """here / there: does the installed / the newest Ollama run this format; None = unknown."""
    s = s or load_settings()
    have, new = await installed(s), await latest(s)
    a, b = (await formats(have, s), await formats(new, s)) if arch else (None, None)
    return {"installed": have, "latest": new, "newer": bool(have and new and number(new) > number(have)),
            "here": None if a is None else arch in a, "there": None if b is None else arch in b}
