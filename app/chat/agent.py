"""The agent loop: stream from the model, run tool calls, repeat."""
import asyncio
import json
import re
import time
import traceback
import uuid

from . import builtin_tools, documents, memory, skills
from ..config import load_settings
from ..generate import media_tools
from ..models import providers
from .mcp_manager import manager


def build_tools(s, chat, emit, before_media=None):
    """Returns (schemas, dispatch) where dispatch[name] = async fn(args) -> str (or a dict from media_tools)."""
    schemas, dispatch = [], {}
    for name, on in s["tools"].items():
        if on and name in builtin_tools.SCHEMAS:
            schemas.append(builtin_tools.schema(name))
            fn = builtin_tools.FUNCS[name]
            dispatch[name] = (lambda f: lambda a: f(s, **a))(fn)
        elif on and name in media_tools.SCHEMAS:
            schemas.append(media_tools.SCHEMAS[name])
            dispatch[name] = (lambda n: lambda a: media_tools.run(n, a, chat, s, emit, before_media))(name)
    if skills.list_skills():
        schemas.append(skills.SCHEMA)
        dispatch["use_skill"] = lambda a: _sync(skills.get_skill(a.get("name", "")))
    if any(x["name"] == "skill-creator" for x in skills.list_skills()):  # switched off: the model does not write skills
        schemas.append(skills.PROPOSE)
        dispatch["propose_skill"] = lambda a: skills.propose(**a)
    if s.get("memory"):
        schemas.extend(memory.SCHEMAS)
        dispatch.update({n: (lambda f: lambda a: f(**a))(f) for n, f in memory.FUNCS.items()})
    if documents.of(chat["messages"]):
        schemas.extend(documents.SCHEMAS)
        for name in ("read_document", "search_document"):
            dispatch[name] = (lambda f: lambda a: f(chat, int(s["num_ctx"]), int(s["tool_result_max_chars"]), **a))(getattr(documents, name))
    for exposed, schema, server, tool in manager.tool_schemas():
        schemas.append(schema)
        dispatch[exposed] = (lambda srv, t: lambda a: srv.call(t, a))(server, tool)
    return schemas, dispatch


async def _sync(v):
    return v


# Everything the model reads is in English: with instructions in another language it starts answering in that language
def _tool_guide(s):
    """Tell the model to use tools on its own (like Claude), and what the user switched off."""
    t, lines = s["tools"], []
    if t.get("web_search"):
        lines.append("- web_search: call it first, before writing anything, whenever the answer could have changed since your training: "
                     "latest or current versions, news, prices, rates, weather, schedules, products, people, companies, anything recent. "
                     "What you remember about such things is out of date, even if it feels certain. "
                     "Not needed for general knowledge, code, translation and reasoning.")
        lines.append("- Sources: name only pages that web_search or fetch_url returned in this chat. Never write a link from memory. "
                     "When the results and your memory disagree, trust the results.")
    if t.get("fetch_url"):
        lines.append("- fetch_url: open a link the user gave, or the best search result, to answer precisely. Cite sources as links.")
    if t.get("read_file") or t.get("list_dir"):
        lines.append("- list_dir / read_file: when it is about the user's files or the workspace folder.")
    if t.get("write_file"):
        lines.append("- write_file: when asked to create or save a file.")
    if t.get("generate_image"):
        lines.append("- generate_image: when asked to draw, generate or show a picture. It appears in the chat at once.")
    if t.get("generate_video"):
        lines.append("- generate_video: when asked for a video, an animation or to animate a picture. Can have sound and spoken lines (sound: true).")
    if t.get("generate_speech"):
        lines.append("- generate_speech: when asked to voice something, read it aloud, record speech or a dialogue. Invent the voices yourself; "
                     "do not imitate the voices of real people.")
    if t.get("generate_sound"):
        lines.append("- generate_sound: when asked for a sound, noise, effect or short music without video.")
    if t.get("run_command"):
        lines.append("- run_command: only when there is no other way; never run dangerous commands.")
    off = [label for n, label in (("web_search", "web search"), ("fetch_url", "opening web pages"), ("write_file", "writing files"),
                                  ("generate_image", "creating images"), ("generate_video", "creating video"),
                                  ("generate_speech", "speech"), ("generate_sound", "creating sounds"), ("run_command", "commands")) if not t.get(n)]
    text = "## Tools\nUse tools on your own when they help to answer better; do not ask permission or announce them.\n" + "\n".join(lines)
    if off:
        text += "\nThe user switched off: " + ", ".join(off) + \
                ". Do not promise to do these; if you cannot answer precisely without them, say so."
    return text


def system_prompt(s, chat=None):
    parts = [s["system_prompt"].strip(),
             # to the hour: with minutes the beginning is new every minute, and the model reads the whole chat again each time
             f"Today is {builtin_tools.today()}, between {time.strftime('%H')}:00 and {time.strftime('%H')}:59. The current year is {time.strftime('%Y')}. "
             "What you learned in training is older than that: never take the year from memory.",
             f"Workspace folder for files: {s['workspace']}",
             _tool_guide(s)]
    sk = skills.list_skills()
    if sk:
        parts.append(
            "## Skills\n"
            "A skill is a set of proven instructions for a certain kind of task. Before answering, check whether the task "
            "matches the description of a skill below. If it does, first call use_skill with its name, read the instructions "
            "and follow them. If the skill is already loaded in this chat (there is a use_skill result), do not load it again."
            "\n<available_skills>\n" +
            "\n".join(f"<skill><name>{x['name']}</name><description>{x['description']}</description></skill>" for x in sk) +
            "\n</available_skills>")
    if s.get("memory"):
        parts.append(memory.prompt(chat))
    parts.append(f"Remember: today is {builtin_tools.today()}. Whatever you remember as the newest, latest, current or best is from "
                 "an earlier year: " + ("search before naming it." if s["tools"].get("web_search") else "say so when you name it."))
    parts.append("Write the answer in the language of the user's last message, whatever language these instructions, "
                 "tool results or web pages are in.")
    return "\n\n".join(parts)


MAX_CALLS_PER_ROUND = 4   # a model spamming tool calls in one reply
MAX_SAME_TOOL = 5         # e.g. web_search at most 5 times per answer
MAX_FORGET = 2            # asked to forget one thing, a model once deleted all the notes
WRAP_UP = ("No more tools: there is enough data. Do not call any more tools, give the user the final answer now "
           "from what you have found, in the language of their last message. If something was not found, say so.")


def _blank(m):
    """An answer that never came (error, stop): nothing in it for the model."""
    return m["role"] == "assistant" and not (m.get("content") or "").strip() and not m.get("tool_calls")


async def _until_cancel(coro, cancel):
    """Runs coro, but returns (False, None) the moment the user presses stop."""
    task = asyncio.ensure_future(coro)
    stop = asyncio.ensure_future(cancel.wait())
    done, _ = await asyncio.wait({task, stop}, return_when=asyncio.FIRST_COMPLETED)
    if task in done:
        stop.cancel()
        return True, task.result()
    task.cancel()  # closes the HTTP stream -> Ollama stops generating right away
    try:
        await task
    except BaseException:
        pass
    return False, None


def _no_stale_year(query, chat):
    """Models add the last year of their training to a query by themselves ("benchmark 2025") and find old pages.
    A year the user has written stays."""
    asked = " ".join(str(m.get("content")) for m in chat["messages"] if m["role"] == "user")
    now = int(time.strftime("%Y"))
    for year in (str(now - 3), str(now - 2)):
        if year not in asked:
            query = re.sub(rf"(?<![\d.-]){year}(?![\d.-])", " ", query)
    return " ".join(query.split())


# tools that go online through Tor; while it is not connected, the person decides in the chat
WEB = ("web_search", "fetch_url")
without_tor = set()  # chats whose present answer may go directly: the person has pressed the button


async def _tor_or_direct(chat, s, emit):
    """Waits for Tor and tells the page how it goes. True: search directly, the person has chosen so."""
    if (s.get("proxy") or "").strip().lower() != "tor":
        return False
    from ..system import tor
    shown = None
    if tor.status()["state"] == "off":
        tor.start()
    while not tor.ready():
        if chat.get("id") in without_tor:
            break
        st = tor.status()
        if st["state"] == "off" and (load_settings().get("proxy") or "").strip().lower() != "tor":
            break  # switched off in the settings while the search was waiting
        now = (st["state"], st["progress"])
        if now != shown:
            shown = now
            emit({"type": "tor", "state": st["state"], "progress": st["progress"]})
        await asyncio.sleep(0.2)
    if shown:
        emit({"type": "tor", "state": "over"})
    return not tor.ready()


async def run_direct(chat, s, emit, cancel, name, args):
    """A button under a picture ("another one", "animate"): runs the media tool without asking the model."""
    tc = {"id": "call_" + uuid.uuid4().hex[:12], "type": "function",
          "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}
    chat["messages"].append({"role": "assistant", "content": "", "tool_calls": [tc]})
    emit({"type": "tool_start", "id": tc["id"], "name": name, "args": args})
    try:
        ok, res = await _until_cancel(media_tools.run(name, args, chat, s, emit), cancel)
        res = res if ok else {"text": "Cancelled by the user."}
    except Exception as e:
        res = {"text": f"Error: {e}"}
    _tool_result(chat, emit, tc["id"], name, res)


def _tool_result(chat, emit, cid, name, res):
    extra = {k: res[k] for k in ("media", "need", "memory", "draft") if res.get(k)}
    chat["messages"].append({"role": "tool", "tool_call_id": cid, "name": name, "content": res["text"], **extra})
    emit({"type": "tool_end", "id": cid, "result": res["text"], **extra})


def _for_model(chat, s):
    """The messages of the chat as the model gets them."""
    msgs = [m for m in chat["messages"] if not _blank(m)]
    return documents.expand(memory.language(msgs, always=bool(documents.of(msgs)), notes=s.get("memory")))


def opening(chat, s):
    """What the model has to read before the next question: kept the same as in run_turn."""
    chat = chat or {"messages": []}
    msgs = [{"role": "system", "content": system_prompt(s, chat)}] + _for_model(chat, s)
    return providers._to_ollama(msgs), build_tools(s, chat, lambda e: None)[0]


async def run_turn(chat, s, emit, cancel, before_media=None):
    """Mutates chat['messages'] in place. emit(dict) sends an event to the UI."""
    from ..models import models_manager
    s = {**s, "num_ctx": await models_manager.fit_ctx(s["model"], s)}
    schemas, dispatch = build_tools(s, chat, emit, before_media)
    if docs := documents.fit(chat, s["num_ctx"]):
        emit({"type": "documents", "documents": docs})  # the page shows how much was read
    local = not s["model"].startswith(providers.API_PREFIX)
    # one page must not fill a small context: a third of it at most
    limit = min(int(s["tool_result_max_chars"]), int(s["num_ctx"] * 1.3)) if local else int(s["tool_result_max_chars"])
    rounds = max(2, int(s["max_tool_rounds"]))
    seen, per_tool = {}, {}
    wrap_up = False
    for rnd in range(rounds):
        final = wrap_up or rnd == rounds - 1
        sysmsg = system_prompt(s, chat) + ("\n\n" + WRAP_UP if final else "")
        msgs = [{"role": "system", "content": sysmsg}] + _for_model(chat, s)
        a = {"role": "assistant", "content": "", "tool_calls": []}
        chat["messages"].append(a)
        emit({"type": "assistant_start"})

        async def consume():
            async for kind, val in providers.stream(msgs, [] if final else schemas, s):
                if kind == "text":
                    a["content"] += val
                    emit({"type": "text", "text": val})
                elif kind == "usage":
                    # how full the context window is: everything sent + the reply = next request's size
                    chat["usage"] = {"tokens": val["prompt"] + val["completion"],
                                     "ctx": int(s["num_ctx"]) if local else None}
                    if val.get("tps"):
                        chat["_tps"] = val["tps"]
                    emit({"type": "usage", **chat["usage"]})
                elif kind == "tool_calls" and not final:
                    a["tool_calls"].extend(val)
                # "thinking" is neither shown nor stored

        try:
            finished, _ = await _until_cancel(consume(), cancel)
        except Exception as e:
            a.pop("tool_calls")
            a["error"] = providers.friendly_error(e, s)  # kept in the chat: otherwise it reopens with no answer and no reason
            emit({"type": "error", "text": a["error"]})
            return
        a["tool_calls"] = a["tool_calls"][:MAX_CALLS_PER_ROUND]
        if not a["tool_calls"]:
            a.pop("tool_calls")
        if not finished or cancel.is_set():
            a.pop("tool_calls", None)  # they will not run
            return
        if not a.get("tool_calls"):
            return

        shown = False  # a picture or video is in the chat: the answer is complete
        for tc in a["tool_calls"]:
            extra = {}
            name = tc["function"]["name"]
            try:
                args = json.loads(tc["function"]["arguments"] or "{}")
            except json.JSONDecodeError:
                args = {}
            if name == "web_search" and (q := _no_stale_year(str(args.get("query") or ""), chat)):
                args["query"] = q
                tc["function"]["arguments"] = json.dumps(args, ensure_ascii=False)  # the chat shows what was really searched
            key = name + json.dumps(args, sort_keys=True, ensure_ascii=False)
            per_tool[name] = per_tool.get(name, 0) + 1
            emit({"type": "tool_start", "id": tc["id"], "name": name, "args": args})
            if cancel.is_set():
                result = "Cancelled by the user."
            elif key in seen:
                # the same call again: a loop. Don't run it, push the model to answer.
                result = "This call with the same arguments was already made, its result is above. Do not repeat it, answer from what you have."
                seen[key] += 1
                if seen[key] >= 2:
                    wrap_up = True
            elif name == "forget" and per_tool[name] > MAX_FORGET:
                result = "Error: not deleted, too many notes at once. To delete everything the user presses Settings → Memory → Forget everything."
            elif per_tool[name] > MAX_SAME_TOOL:
                result = f"The limit of {name} calls for one answer is reached. Answer from what you have."
                wrap_up = True
            elif name not in dispatch:
                result = f"Tool '{name}' is not available."
            else:
                seen[key] = 0
                try:
                    run = dispatch[name]
                    if name in WEB:
                        ok, direct = await _until_cancel(_tor_or_direct(chat, s, emit), cancel)
                        if direct:
                            run = lambda a, f=builtin_tools.FUNCS[name]: f({**s, "proxy": ""}, **a)
                    ok, res = (False, None) if cancel.is_set() else await _until_cancel(run(args), cancel)
                    if ok and isinstance(res, dict):
                        extra, res = res, res["text"]
                        shown = shown or bool(extra.get("media") or extra.get("need"))
                    result = str(res) if ok else "Cancelled by the user."
                except TypeError as e:
                    result = f"Error: wrong arguments: {e}"
                except Exception as e:
                    result = f"Error: {type(e).__name__}: {e}"
                    traceback.print_exc()
            if len(result) > limit:
                result = result[:limit] + f"\n\n[...cut, {len(result)} characters in total]"
            _tool_result(chat, emit, tc["id"], name, {**extra, "text": result})
            if cancel.is_set():
                return
        if shown:  # don't load the chat model back just to say "here you go"
            return
