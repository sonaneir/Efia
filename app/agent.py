"""The agent loop: stream from the model, run tool calls, repeat."""
import asyncio
import json
import time
import traceback
import uuid

from . import builtin_tools, media_tools, providers, skills
from .mcp_manager import manager


def build_tools(s, chat, emit, before_media=None):
    """Returns (schemas, dispatch) where dispatch[name] = async fn(args) -> str (or a dict from media_tools)."""
    schemas, dispatch = [], {}
    for name, on in s["tools"].items():
        if on and name in builtin_tools.SCHEMAS:
            schemas.append(builtin_tools.SCHEMAS[name])
            fn = builtin_tools.FUNCS[name]
            dispatch[name] = (lambda f: lambda a: f(s, **a))(fn)
        elif on and name in media_tools.SCHEMAS:
            schemas.append(media_tools.SCHEMAS[name])
            dispatch[name] = (lambda n: lambda a: media_tools.run(n, a, chat, s, emit, before_media))(name)
    if skills.list_skills():
        schemas.append(skills.SCHEMA)
        dispatch["use_skill"] = lambda a: _sync(skills.get_skill(a.get("name", "")))
    for exposed, schema, server, tool in manager.tool_schemas():
        schemas.append(schema)
        dispatch[exposed] = (lambda srv, t: lambda a: srv.call(t, a))(server, tool)
    return schemas, dispatch


async def _sync(v):
    return v


def _tool_guide(s):
    """Tell the model to use tools on its own (like Claude), and what the user switched off."""
    t = s["tools"]
    on, lines = [], []
    if t.get("web_search"):
        on.append("web_search")
        lines.append("- web_search — сам, без вопроса, когда ответ зависит от свежих или проверяемых фактов: "
                     "новости, цены, курсы, погода, версии программ, расписания, люди и компании, всё после твоей даты обучения, "
                     "или когда не уверен. Для общих знаний, кода, переводов и рассуждений поиск не нужен.")
    if t.get("fetch_url"):
        on.append("fetch_url")
        lines.append("- fetch_url — открыть ссылку, которую дал пользователь, или лучший результат поиска, чтобы ответить точно. "
                     "Указывай источники ссылками.")
    if t.get("read_file") or t.get("list_dir"):
        lines.append("- list_dir / read_file — когда речь о файлах пользователя или рабочей папке.")
    if t.get("write_file"):
        lines.append("- write_file — когда просят создать или сохранить файл.")
    if t.get("generate_image"):
        lines.append("- generate_image — когда просят нарисовать, сгенерировать или показать картинку. Картинка сразу появится в чате.")
    if t.get("generate_video"):
        lines.append("- generate_video — когда просят видео, анимацию или оживить картинку. Может быть со звуком и репликами (sound: true).")
    if t.get("generate_speech"):
        lines.append("- generate_speech — когда просят озвучить, прочитать вслух, записать речь или диалог. Голоса придумывай сам; "
                     "не имитируй голоса реальных людей.")
    if t.get("generate_sound"):
        lines.append("- generate_sound — когда просят звук, шум, эффект или короткую музыку без видео.")
    if t.get("run_command"):
        lines.append("- run_command — только когда без команды не обойтись; опасные команды не запускай.")
    off = [label for n, label in (("web_search", "поиск в интернете"), ("fetch_url", "открытие веб-страниц"),
                                  ("write_file", "запись файлов"), ("generate_image", "создание картинок"),
                                  ("generate_video", "создание видео"), ("generate_speech", "озвучка"), ("generate_sound", "создание звуков"), ("run_command", "команды")) if not t.get(n)]
    text = "## Инструменты\nИспользуй инструменты сам, когда они помогают ответить лучше; не спрашивай разрешения и не объявляй заранее.\n" + "\n".join(lines)
    if off:
        text += "\nПользователь выключил: " + ", ".join(off) + \
                ". Не обещай этого делать; если без этого не ответить точно — так и скажи."
    return text


def system_prompt(s):
    parts = [s["system_prompt"].strip(),
             f"Текущая дата и время: {time.strftime('%Y-%m-%d %H:%M')}.",
             f"Рабочая папка для файлов: {s['workspace']}"]
    parts.append(_tool_guide(s))
    sk = skills.list_skills()
    if sk:
        parts.append(
            "## Скиллы\n"
            "Скилл — набор проверенных инструкций для определённого типа задач. Перед ответом проверь, "
            "подходит ли задача под описание одного из скиллов ниже. Если подходит — сначала вызови "
            "use_skill с его именем, прочитай инструкции и следуй им. Если скилл уже загружен в этом чате "
            "(есть результат use_skill), повторно не загружай.\n<available_skills>\n" +
            "\n".join(f"<skill><name>{x['name']}</name><description>{x['description']}</description></skill>" for x in sk) +
            "\n</available_skills>")
    return "\n\n".join(parts)


MAX_CALLS_PER_ROUND = 4   # a model spamming tool calls in one reply
MAX_SAME_TOOL = 5         # e.g. web_search at most 5 times per answer
WRAP_UP = ("Хватит инструментов: данных уже достаточно. Не вызывай больше инструменты — "
           "сразу дай пользователю итоговый ответ по тому, что уже нашёл. Если чего-то не нашёл, так и скажи.")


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


async def run_direct(chat, s, emit, cancel, name, args):
    """A button under a picture ("another one", "animate"): runs the media tool without asking the model."""
    tc = {"id": "call_" + uuid.uuid4().hex[:12], "type": "function",
          "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}
    chat["messages"].append({"role": "assistant", "content": "", "tool_calls": [tc]})
    emit({"type": "tool_start", "id": tc["id"], "name": name, "args": args})
    try:
        ok, res = await _until_cancel(media_tools.run(name, args, chat, s, emit), cancel)
        res = res if ok else {"text": "Отменено пользователем."}
    except Exception as e:
        res = {"text": f"Ошибка: {e}"}
    _tool_result(chat, emit, tc["id"], name, res)


def _tool_result(chat, emit, cid, name, res):
    extra = {k: res[k] for k in ("media", "need") if res.get(k)}
    chat["messages"].append({"role": "tool", "tool_call_id": cid, "name": name, "content": res["text"], **extra})
    emit({"type": "tool_end", "id": cid, "result": res["text"], **extra})


async def run_turn(chat, s, emit, cancel, before_media=None):
    """Mutates chat['messages'] in place. emit(dict) sends an event to the UI."""
    schemas, dispatch = build_tools(s, chat, emit, before_media)
    limit = int(s["tool_result_max_chars"])
    rounds = max(2, int(s["max_tool_rounds"]))
    seen, per_tool = {}, {}
    wrap_up = False
    for rnd in range(rounds):
        final = wrap_up or rnd == rounds - 1
        sysmsg = system_prompt(s) + ("\n\n" + WRAP_UP if final else "")
        msgs = [{"role": "system", "content": sysmsg}] + chat["messages"]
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
                    local = not s["model"].startswith(providers.API_PREFIX)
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
            emit({"type": "error", "text": providers.friendly_error(e, s)})
            return
        a["tool_calls"] = a["tool_calls"][:MAX_CALLS_PER_ROUND]
        if not a["tool_calls"]:
            a.pop("tool_calls")
        if not finished or cancel.is_set() or not a.get("tool_calls"):
            return

        shown = False  # a picture or video is in the chat: the answer is complete
        for tc in a["tool_calls"]:
            extra = {}
            name = tc["function"]["name"]
            try:
                args = json.loads(tc["function"]["arguments"] or "{}")
            except json.JSONDecodeError:
                args = {}
            key = name + json.dumps(args, sort_keys=True, ensure_ascii=False)
            per_tool[name] = per_tool.get(name, 0) + 1
            emit({"type": "tool_start", "id": tc["id"], "name": name, "args": args})
            if cancel.is_set():
                result = "Отменено пользователем."
            elif key in seen:
                # the same call again: a loop. Don't run it, push the model to answer.
                result = "Этот вызов с теми же аргументами уже был, результат выше. Не повторяй его — отвечай по найденному."
                seen[key] += 1
                if seen[key] >= 2:
                    wrap_up = True
            elif per_tool[name] > MAX_SAME_TOOL:
                result = f"Лимит вызовов {name} на один ответ исчерпан. Отвечай по уже найденному."
                wrap_up = True
            elif name not in dispatch:
                result = f"Инструмент '{name}' недоступен."
            else:
                seen[key] = 0
                try:
                    ok, res = await _until_cancel(dispatch[name](args), cancel)
                    if ok and isinstance(res, dict):
                        extra, res = res, res["text"]
                        shown = True
                    result = str(res) if ok else "Отменено пользователем."
                except TypeError as e:
                    result = f"Неверные аргументы: {e}"
                except Exception as e:
                    result = f"Ошибка: {type(e).__name__}: {e}"
                    traceback.print_exc()
            if len(result) > limit:
                result = result[:limit] + f"\n\n[...обрезано, всего {len(result)} символов]"
            _tool_result(chat, emit, tc["id"], name, {**extra, "text": result})
            if cancel.is_set():
                return
        if shown:  # don't load the chat model back just to say "here you go"
            return
