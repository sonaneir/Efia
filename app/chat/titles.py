"""Chat titles by meaning, like in Claude: "Розовые наушники Logitech", not the first message cut in half."""
import re

from ..models import providers

RETITLE_AT = 4  # the talk may have moved on: name it once more after this many user messages
PROMPT = ("Write a short title for this conversation: 2-5 words, the topic itself, not a retelling of the question. "
          "If a picture or a video was asked for, name what it shows, without words like picture, image, video or generation. "
          "Start with a capital letter; no quotes, emoji or final period. Do not answer the conversation. Write only the title.")


def users(chat):
    return sum(m["role"] == "user" for m in chat["messages"])


def due(chat):
    if chat.get("renamed"):
        return False  # the user's own name is never touched
    n, done = users(chat), chat.get("titled", 0)
    return n > 0 and (not done or done < RETITLE_AT <= n)


def fallback(text):
    """Until the model names the chat: the first words, capitalized, cut between words."""
    t = " ".join(text.split())
    if len(t) > 40:
        t = (t[:40].rsplit(" ", 1)[0] or t[:40]).rstrip(" ,.:;—-") + "…"
    return t[:1].upper() + t[1:]


def clean(text):
    text = re.sub(r"<think>.*?(</think>|$)", "", text, flags=re.S).strip()
    t = next((x.strip() for x in text.splitlines() if x.strip()), "")
    t = re.sub(r"^(название|заголовок|title|тема)\s*:\s*", "", t.strip("#*_ "), flags=re.I)
    t = " ".join(t.strip("\"'«»“”„`*_ .!").split())
    if not t or len(t) > 70:  # it answered the question instead of naming it
        return ""
    return t[:1].upper() + t[1:]


async def make(chat, s):
    talk = []
    for m in chat["messages"]:
        if m["role"] in ("user", "assistant") and (m.get("content") or "").strip():
            who = "User" if m["role"] == "user" else "Assistant"
            docs = "".join(f"[{d['name']}] " for d in m.get("documents") or [])
            talk.append(f"{who}: {docs}{m['content'].strip()[:400]}")
        elif m["role"] == "assistant" and m.get("tool_calls"):
            for tc in m["tool_calls"]:
                if tc["function"]["name"] in ("generate_image", "generate_video"):
                    talk.append("Assistant creates: " + tc["function"]["arguments"][:200])
    last = next((m["content"].strip()[:200] for m in reversed(chat["messages"]) if m["role"] == "user" and (m.get("content") or "").strip()), "")
    talk = talk[:2] + talk[2:][-6:]
    msgs = [{"role": "system", "content": PROMPT},
            {"role": "user", "content": "<conversation>\n" + "\n".join(talk) + "\n</conversation>\n\n"
             f"The title must be in the language of this message by the user: «{last}»\nTitle:"}]
    out = ""
    stream = providers.stream(msgs, [], {**s, "temperature": 0.2, "think": False})
    try:
        async for kind, val in stream:
            if kind == "text":
                out += val
                if len(out) > 400 or "\n" in out.strip():
                    break
    except providers.ProviderError:
        return ""
    finally:
        await stream.aclose()
    return clean(out)
