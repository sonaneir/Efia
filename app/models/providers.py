"""Streaming clients: Ollama, and any OpenAI-compatible server (LM Studio, llama.cpp, vLLM, OpenRouter, OpenAI…).

Both clients yield the same events:
  ("text", str) | ("thinking", str) | ("tool_calls", [ {id, type, function:{name, arguments:str}} ])
"""
import asyncio
import json
import re
import uuid
from urllib.parse import urlparse

import httpx


class ProviderError(Exception):
    pass


_NO_MEMORY = ("out of memory", "requires more system memory", "cuda error", "process has terminated", "failed to allocate", "unable to allocate")


def no_memory(text):
    """Did the model fail because video memory or RAM was taken by something else?"""
    low = text.lower()
    return any(x in low for x in _NO_MEMORY)


def friendly_error(e, s=None):
    """Turns raw runner errors into something a user can act on."""
    t = str(e)
    low = t.lower()
    provider = ""
    if s and s["model"].startswith(API_PREFIX):
        try:
            provider = find(s["model"], s)[0]["name"]
        except ProviderError:
            pass
    if no_memory(t):
        return "Модели не хватило памяти: её занимает другая программа или модель слишком большая. Закройте игры и тяжёлые программы или выберите модель поменьше."
    if not provider and ("unknown pre-tokenizer" in low or "unknown model architecture" in low):
        m = re.search(r"unknown (?:model architecture|pre-tokenizer type): '([^']+)'", t)
        return f"Установленная Ollama не знает формат этой модели ({m.group(1) if m else '?'})."  # the page adds the update button
    if not provider and "error loading model" in low:
        return "Ollama не смогла загрузить эту модель. Подробности: " + t[:300]
    if isinstance(e, (httpx.ConnectError, httpx.ConnectTimeout)):
        if provider:
            return f"{provider} не отвечает. Проверьте адрес и что сервер запущен."
        return "Ollama не отвечает. Убедитесь, что она запущена."
    return f"{type(e).__name__}: {t}" if not isinstance(e, ProviderError) else t


def _strip_data_url(u: str) -> str:
    return u.split(",", 1)[1] if u.startswith("data:") else u


def _safe_args(a):
    if isinstance(a, dict):
        return a
    try:
        return json.loads(a or "{}")
    except Exception:
        return {}


def user_text(m, blind=False):
    """The user's message with a note about attached videos (a video is sent as its frames). blind: the model can't see pictures."""
    text, imgs = m.get("content") or "", m.get("images") or []
    if not imgs:
        return text
    if blind:
        what = "a video" if m.get("videos") else "a picture" if len(imgs) == 1 else f"{len(imgs)} pictures"
        return text + (f"\n\n[The user attached {what}, but this model cannot see pictures. If the request needs looking at it, say so and "
                       "advise choosing a model marked \"sees images\". Do not guess what is shown.]")
    for v in m.get("videos") or []:
        times = ", ".join(f"{int(t) // 60}:{int(t) % 60:02d}" for t in v["times"])
        text += (f"\n\n[Attached video \"{v['name']}\", {round(v['duration'])} s long. Images {v['start'] + 1}-{v['start'] + len(v['times'])} of this message "
                 f"are its frames in order, at {times}. Treat them as one video. Its sound is not available to you.]")
    return text


# ---------------------------------------------------------------- Ollama native
def _to_ollama(msgs, blind=False):
    out = []
    for m in msgs:
        r = m["role"]
        if r == "tool":
            out.append({"role": "tool", "content": m["content"], "tool_name": m.get("name", "")})
        elif r == "assistant":
            o = {"role": "assistant", "content": m.get("content") or ""}
            if m.get("tool_calls"):
                o["tool_calls"] = [
                    {"function": {"name": tc["function"]["name"], "arguments": _safe_args(tc["function"]["arguments"])}}
                    for tc in m["tool_calls"]
                ]
            out.append(o)
        else:
            o = {"role": r, "content": user_text(m, blind)}
            if m.get("images") and not blind:
                o["images"] = [_strip_data_url(i) for i in m["images"]]
            out.append(o)
    return out


async def stream_ollama(msgs, tools, s):
    base = s["base_url"].rstrip("/").removesuffix("/v1")
    from . import models_manager
    blind = any(m.get("images") for m in msgs) and await models_manager.sees_images(s["model"], s) is False
    body = {
        "model": s["model"],
        "messages": _to_ollama(msgs, blind),
        "stream": True,
        "options": {"temperature": s["temperature"], "num_ctx": await models_manager.fit_ctx(s["model"], s)},
    }
    if tools:
        body["tools"] = tools
    # explicit false matters: reasoning models (qwen3 etc.) think by default otherwise
    body["think"] = bool(s.get("think"))

    if s["model"] not in models_manager.session_models:  # another model of Efia's in memory: free it first
        await models_manager.activate(s["model"], preload=False, s=s)
    models_manager.session_models.add(s["model"])
    retried = False
    async with httpx.AsyncClient(timeout=httpx.Timeout(None, connect=10)) as c:
        for attempt in range(3):
            async with c.stream("POST", f"{base}/api/chat", json=body) as r:
                if r.status_code >= 400:
                    err = (await r.aread()).decode("utf-8", "replace")
                    # model without thinking support -> retry without it
                    if attempt == 0 and "think" in body and "think" in err.lower():
                        body.pop("think")
                        continue
                    # the video card may still be busy with a picture or a game: free what is ours and try once more
                    if attempt < 2 and no_memory(err) and not retried:
                        retried = True
                        await models_manager.unload([s["model"]], s)
                        await asyncio.sleep(4)
                        continue
                    raise ProviderError(f"Ollama {r.status_code}: {err}")
                async for line in r.aiter_lines():
                    if not line.strip():
                        continue
                    d = json.loads(line)
                    if d.get("error"):
                        raise ProviderError(d["error"])
                    if d.get("done"):
                        yield ("usage", {"prompt": d.get("prompt_eval_count", 0), "completion": d.get("eval_count", 0),
                                         "tps": round(d["eval_count"] / d["eval_duration"] * 1e9, 1)
                                         if d.get("eval_count") and d.get("eval_duration") else None})
                    msg = d.get("message") or {}
                    if msg.get("thinking"):
                        yield ("thinking", msg["thinking"])
                    if msg.get("content"):
                        yield ("text", msg["content"])
                    if msg.get("tool_calls"):
                        yield ("tool_calls", [
                            {
                                "id": "call_" + uuid.uuid4().hex[:12],
                                "type": "function",
                                "function": {
                                    "name": tc["function"]["name"],
                                    "arguments": json.dumps(tc["function"].get("arguments") or {}, ensure_ascii=False),
                                },
                            }
                            for tc in msg["tool_calls"]
                        ])
                return


# ---------------------------------------------------------------- OpenAI-compatible
def _to_openai(msgs):
    out, waiting = [], []  # waiting: tool calls without a result (the user pressed stop); APIs refuse such a history

    def close():
        out.extend({"role": "tool", "tool_call_id": i, "content": "Cancelled by the user."} for i in waiting)
        waiting.clear()

    for m in msgs:
        r = m["role"]
        if r == "tool":
            if m["tool_call_id"] not in waiting:
                continue
            waiting.remove(m["tool_call_id"])
        else:
            close()
        if r == "tool":
            out.append({"role": "tool", "tool_call_id": m["tool_call_id"], "content": m["content"]})
        elif r == "assistant":
            o = {"role": "assistant", "content": m.get("content") or ""}
            if m.get("tool_calls"):
                o["tool_calls"] = m["tool_calls"]
                waiting.extend(tc["id"] for tc in m["tool_calls"])
            out.append(o)
        elif r == "user" and m.get("images"):
            parts = [{"type": "text", "text": user_text(m) or "Describe the picture."}]
            parts += [{"type": "image_url", "image_url": {"url": i}} for i in m["images"]]
            out.append({"role": "user", "content": parts})
        else:
            out.append({"role": r, "content": m.get("content") or ""})
    close()
    return out


async def stream_openai(msgs, tools, s):
    p, name = find(s["model"], s)
    body = {"model": name, "messages": _to_openai(msgs), "stream": True, "temperature": s["temperature"],
            "stream_options": {"include_usage": True}}
    if tools:
        body["tools"] = tools
    url = f"{api_base(p['url'])}/chat/completions"
    async with httpx.AsyncClient(timeout=httpx.Timeout(None, connect=10)) as c:
        for _ in range(4):
            async with c.stream("POST", url, json=body, headers=_headers(p)) as r:
                if r.status_code >= 400:
                    err = (await r.aread()).decode("utf-8", "replace")
                    # not every server or model takes every option: drop the one it complains about and ask again
                    extra = next((k for k in ("stream_options", "temperature", "tools") if k in body and
                                  (k in err.lower() or k == "tools" and "tool use" in err.lower())), None)
                    if extra and r.status_code in (400, 404, 422):
                        body.pop(extra)
                        continue
                    raise ProviderError(f"{p['name']} {r.status_code}: {_error_text(err)}")
                async for ev in _read_openai(r, p):
                    yield ev
                return
    raise ProviderError(f"{p['name']}: {_error_text(err)}")


def _error_text(raw):
    try:
        d = json.loads(raw)
        d = d[0] if isinstance(d, list) else d
        e = d.get("error", d)
        return str(e.get("message") or e.get("detail") or e)[:600] if isinstance(e, dict) else str(e)[:600]
    except Exception:
        return raw[:600]


async def _read_openai(r, p):
    calls = {}
    async for line in r.aiter_lines():
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            break
        d = json.loads(data)
        if d.get("error"):
            raise ProviderError(f"{p['name']}: {_error_text(data)}")
        if d.get("usage"):
            u = d["usage"]
            yield ("usage", {"prompt": u.get("prompt_tokens", 0), "completion": u.get("completion_tokens", 0)})
        if not d.get("choices"):
            continue
        delta = d["choices"][0].get("delta") or {}
        think = delta.get("reasoning_content") or delta.get("reasoning")
        if think:
            yield ("thinking", think)
        if delta.get("content"):
            yield ("text", delta["content"])
        for tc in delta.get("tool_calls") or []:
            slot = calls.setdefault(tc.get("index", 0), {
                "id": tc.get("id") or "call_" + uuid.uuid4().hex[:12],
                "type": "function",
                "function": {"name": "", "arguments": ""},
            })
            f = tc.get("function") or {}
            slot["function"]["name"] += f.get("name") or ""
            slot["function"]["arguments"] += f.get("arguments") or ""
    if calls:
        yield ("tool_calls", [calls[i] for i in sorted(calls)])


API_PREFIX = "api:"  # models of other providers: "api:<provider id>::<model>"
# known local servers: the settings page looks for them on their usual ports
LOCAL_SERVERS = [("lmstudio", "LM Studio", 1234), ("llamacpp", "llama.cpp", 8080), ("vllm", "vLLM", 8000),
                 ("jan", "Jan", 1337), ("koboldcpp", "KoboldCpp", 5001)]
_NOT_CHAT = re.compile(r"embed|whisper|tts|dall-e|moderation|rerank|transcri|imagen|gpt-image|veo-|sora|realtime|speech", re.I)


def _headers(p):
    h = {"Content-Type": "application/json"}
    if p.get("key"):
        h["Authorization"] = f"Bearer {p['key']}"
    return h


def api_base(url):
    """What people paste: with or without /v1, sometimes with the whole path to chat/completions."""
    u = re.sub(r"/(chat/completions|models)$", "", url.strip().rstrip("/"))
    if "://" not in u:
        u = ("http://" if is_local("http://" + u) else "https://") + u
    return u if re.search(r"/(v\d+\w*|openai)$", u) else u + "/v1"


def is_local(url):
    """Is the server on this computer or in the home network?"""
    h = (urlparse(url if "://" in url else "http://" + url).hostname or "").lower()
    return h == "localhost" or h.endswith(".local") or bool(re.match(r"(127|10|192\.168|172\.(1[6-9]|2\d|3[01]))\.", h)) or h == "::1"


def find(model, s):
    """"api:<id>::<model>" -> (provider, model). Ids without a provider come from older versions: the first one."""
    rest = model[len(API_PREFIX):]
    pid, sep, name = rest.partition("::")
    ps = s.get("providers") or []
    p = next((p for p in ps if p["id"] == pid), None) if sep else (ps[0] if ps else None)
    if not p:
        raise ProviderError("Провайдер этой модели удалён из настроек. Выберите другую модель.")
    return p, name if sep else rest


def stream(msgs, tools, s):
    return (stream_openai if s["model"].startswith(API_PREFIX) else stream_ollama)(msgs, tools, s)


async def list_provider_models(p, timeout=8):
    async with httpx.AsyncClient(timeout=timeout) as c:
        r = await c.get(f"{api_base(p['url'])}/models", headers=_headers(p))
        if r.status_code >= 400:
            raise ProviderError(f"{r.status_code}: {_error_text(r.text)}")
        ids = [str(m["id"]).removeprefix("models/") for m in r.json().get("data") or []]
        return [i for i in ids if not _NOT_CHAT.search(i)]


async def check(p):
    """How many models the address and key give access to; raises when something is wrong."""
    ids = await list_provider_models(p, 12)
    if "openrouter.ai" in p["url"]:  # its list is public, so a wrong key would go unnoticed
        async with httpx.AsyncClient(timeout=12) as c:
            r = await c.get(f"{api_base(p['url'])}/key", headers=_headers(p))
            if r.status_code >= 400:
                raise ProviderError(f"{r.status_code}: {_error_text(r.text)}")
    return len(ids)


async def list_api_models(s):
    """[(provider, [model ids] or exception)]"""
    ps = s.get("providers") or []
    res = await asyncio.gather(*(list_provider_models(p) for p in ps), return_exceptions=True)
    return list(zip(ps, res))


async def detect():
    """Model servers already running on this computer."""
    async def probe(pid, name, port):
        p = {"id": pid, "name": name, "url": f"http://127.0.0.1:{port}/v1", "key": ""}
        try:
            return {**p, "models": len(await list_provider_models(p, 1.5))}
        except ProviderError as e:  # it answers, but wants a key
            return {**p, "models": 0} if str(e).startswith(("401", "403")) else None
        except Exception:
            return None
    return [x for x in await asyncio.gather(*(probe(*x) for x in LOCAL_SERVERS)) if x]
