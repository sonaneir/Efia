"""Chat titles by meaning, like in Claude: "Розовые наушники Logitech", not the first message cut in half."""
import re

from . import providers

RETITLE_AT = 4  # the talk may have moved on: name it once more after this many user messages
PROMPT = ("Придумай короткое название для этого разговора: 2–5 слов, суть темы, а не пересказ вопроса. "
          "Если просили картинку или видео, назови то, что на них, без слов «картинка», «видео», «генерация». "
          "На том же языке, на котором пишет пользователь. С заглавной буквы, без кавычек, эмодзи и точки в конце. "
          "На сам разговор не отвечай. Напиши только название.")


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
            who = "Пользователь" if m["role"] == "user" else "Ассистент"
            talk.append(f"{who}: {m['content'].strip()[:400]}")
        elif m["role"] == "assistant" and m.get("tool_calls"):
            for tc in m["tool_calls"]:
                if tc["function"]["name"] in ("generate_image", "generate_video"):
                    talk.append("Ассистент создаёт: " + tc["function"]["arguments"][:200])
    talk = talk[:2] + talk[2:][-6:]
    msgs = [{"role": "system", "content": PROMPT},
            {"role": "user", "content": "<разговор>\n" + "\n".join(talk) + "\n</разговор>\n\nНазвание:"}]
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
