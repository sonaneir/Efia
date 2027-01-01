"""Short human descriptions of models, like Claude's model picker:
one line on what it's good for, plus a few tags."""
import re


def _billions(text):
    """'27.3B' -> 27.3; '35B-A3B' -> (35, 3)."""
    t = text or ""
    moe = re.search(r"(\d+(?:\.\d+)?)\s*[Bb][-_ ]?A(\d+(?:\.\d+)?)\s*[Bb]", t)
    if moe:
        return float(moe.group(1)), float(moe.group(2))
    m = re.search(r"(?<![\d.])(\d+(?:\.\d+)?)\s*[Bb](?![a-z])", t)
    return (float(m.group(1)), None) if m else (None, None)


def describe(name, caps=None, params="", hf_tags=None, pipeline=""):
    """caps: Ollama capabilities (tools/vision/thinking/...); hf_tags: Hugging Face tags."""
    low = (name + " " + " ".join(hf_tags or [])).lower()
    caps = set(caps or [])
    total, active = _billions(name)
    if total is None:
        total, _ = _billions(params)

    code = bool(re.search(r"coder|code|devstral|codestral|starcoder|codegemma|programming", low))
    vision = "vision" in caps or pipeline == "image-text-to-text" or bool(re.search(r"\bvl\b|-vl|vision|llava|image-text", low))
    reason = "thinking" in caps or bool(re.search(r"reason|thinking|\br1\b|-r1|qwq", low))
    uncensored = bool(re.search(r"abliterat|uncensor|heretic|dolphin|unfilter|nsfw|\bfree\b|-free", low))
    tools = "tools" in caps if caps else None
    fast_moe = active is not None and active <= 12

    if code:
        summary = "Для программирования"
    elif total is None:
        summary = "Универсальная"
    elif total <= 4 or fast_moe and total <= 20:
        summary = "Очень быстрая, для простых задач"
    elif total <= 14 or fast_moe:
        summary = "Быстрая, для повседневных задач"
    elif total <= 40:
        summary = "Умная, для сложных задач"
    else:
        summary = "Самая мощная, но медленная"
    if fast_moe and not code:
        summary += " — быстрая за счёт MoE"

    tags = []
    if uncensored:
        tags.append("без цензуры")
    if vision:
        tags.append("видит картинки")
    if code and summary != "Для программирования":
        tags.append("код")
    if reason:
        tags.append("рассуждения")
    if tools is False:
        tags.append("без инструментов")  # can't search the web / use files
    return {"summary": summary, "tags": tags}
