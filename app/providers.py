"""Streaming clients for local LLM servers.

Both providers yield the same events:
  ("text", str) | ("thinking", str) | ("tool_calls", [ {id, type, function:{name, arguments:str}} ])
"""
import json
import uuid

import httpx


class ProviderError(Exception):
    pass


def friendly_error(e):
    """Turns raw runner errors into something a user can act on."""
    t = str(e)
    low = t.lower()
    if "unknown pre-tokenizer" in low or "unknown model architecture" in low or "error loading model" in low:
        return ("Эта модель не запускается в текущей версии Ollama — её формат слишком новый. "
                "Обновите Ollama (ollama.com/download) и попробуйте снова. Подробности: " + t[:300])
    if "requires more system memory" in low or "out of memory" in low:
        return "Не хватает памяти для этой модели. Выберите модель поменьше или закройте другие программы. " + t[:200]
    if isinstance(e, (httpx.ConnectError, httpx.ConnectTimeout)):
        return "Ollama не отвечает. Убедитесь, что она запущена."
    return f"{type(e).__name__}: {t}" if not isinstance(e, ProviderError) else t


def _headers(s):
    h = {"Content-Type": "application/json"}
    if s.get("api_key"):
        h["Authorization"] = f"Bearer {s['api_key']}"
    return h


def _strip_data_url(u: str) -> str:
    return u.split(",", 1)[1] if u.startswith("data:") else u


def _safe_args(a):
    if isinstance(a, dict):
        return a
    try:
        return json.loads(a or "{}")
    except Exception:
        return {}


# ---------------------------------------------------------------- Ollama native
def _to_ollama(msgs):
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
            o = {"role": r, "content": m.get("content") or ""}
            if m.get("images"):
                o["images"] = [_strip_data_url(i) for i in m["images"]]
            out.append(o)
    return out


async def stream_ollama(msgs, tools, s):
    base = s["base_url"].rstrip("/").removesuffix("/v1")
    s = {**s, "api_key": ""}  # the API key belongs to api_url, never send it to Ollama
    body = {
        "model": s["model"],
        "messages": _to_ollama(msgs),
        "stream": True,
        "options": {"temperature": s["temperature"], "num_ctx": int(s["num_ctx"])},
    }
    if tools:
        body["tools"] = tools
    # explicit false matters: reasoning models (qwen3 etc.) think by default otherwise
    body["think"] = bool(s.get("think"))

    from . import models_manager
    if s["model"] not in models_manager.session_models:  # another model of Orin's in memory: free it first
        await models_manager.activate(s["model"], preload=False, s=s)
    models_manager.session_models.add(s["model"])
    async with httpx.AsyncClient(timeout=httpx.Timeout(None, connect=10)) as c:
        for attempt in range(2):
            async with c.stream("POST", f"{base}/api/chat", json=body, headers=_headers(s)) as r:
                if r.status_code >= 400:
                    err = (await r.aread()).decode("utf-8", "replace")
                    # model without thinking support -> retry without it
                    if attempt == 0 and "think" in body and "think" in err.lower():
                        body.pop("think")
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
    out = []
    for m in msgs:
        r = m["role"]
        if r == "tool":
            out.append({"role": "tool", "tool_call_id": m["tool_call_id"], "content": m["content"]})
        elif r == "assistant":
            o = {"role": "assistant", "content": m.get("content") or ""}
            if m.get("tool_calls"):
                o["tool_calls"] = m["tool_calls"]
            out.append(o)
        elif r == "user" and m.get("images"):
            parts = [{"type": "text", "text": m.get("content") or ""}]
            parts += [{"type": "image_url", "image_url": {"url": i}} for i in m["images"]]
            out.append({"role": "user", "content": parts})
        else:
            out.append({"role": r, "content": m.get("content") or ""})
    return out


async def stream_openai(msgs, tools, s):
    base = s["api_url"].rstrip("/")
    if not base.endswith("/v1"):
        base += "/v1"
    body = {"model": s["model"], "messages": _to_openai(msgs), "stream": True, "temperature": s["temperature"],
            "stream_options": {"include_usage": True}}
    if tools:
        body["tools"] = tools
    calls = {}
    async with httpx.AsyncClient(timeout=httpx.Timeout(None, connect=10)) as c:
        async with c.stream("POST", f"{base}/chat/completions", json=body, headers=_headers(s)) as r:
            if r.status_code >= 400:
                raise ProviderError(f"{r.status_code}: {(await r.aread()).decode('utf-8', 'replace')}")
            async for line in r.aiter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                d = json.loads(data)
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


API_PREFIX = "api:"  # model ids from the API source look like "api:<id>"


def stream(msgs, tools, s):
    if s["model"].startswith(API_PREFIX):
        return stream_openai(msgs, tools, {**s, "model": s["model"][len(API_PREFIX):]})
    return stream_ollama(msgs, tools, s)


async def list_api_models(s):
    if not s.get("api_url"):
        return []
    base = s["api_url"].rstrip("/")
    if not base.endswith("/v1"):
        base += "/v1"
    async with httpx.AsyncClient(timeout=8) as c:
        r = await c.get(f"{base}/models", headers=_headers(s))
        r.raise_for_status()
        return [m["id"] for m in r.json().get("data", [])]
