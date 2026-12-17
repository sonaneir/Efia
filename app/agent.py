"""The agent loop: stream from the model, run tool calls, repeat."""
import json
import time
import traceback

from . import builtin_tools, providers, skills
from .mcp_manager import manager


def build_tools(s):
    """Returns (schemas, dispatch) where dispatch[name] = async fn(args) -> str."""
    schemas, dispatch = [], {}
    for name, on in s["tools"].items():
        if on and name in builtin_tools.SCHEMAS:
            schemas.append(builtin_tools.SCHEMAS[name])
            fn = builtin_tools.FUNCS[name]
            dispatch[name] = (lambda f: lambda a: f(s, **a))(fn)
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
    if t.get("run_command"):
        lines.append("- run_command — только когда без команды не обойтись; опасные команды не запускай.")
    off = [n for n, label in (("web_search", "поиск в интернете"), ("fetch_url", "открытие веб-страниц"),
                              ("write_file", "запись файлов"), ("run_command", "команды")) if not t.get(n)]
    text = "## Инструменты\nИспользуй инструменты сам, когда они помогают ответить лучше; не спрашивай разрешения и не объявляй заранее.\n" + "\n".join(lines)
    if off:
        text += "\nПользователь выключил: " + ", ".join(label for n, label in (("web_search", "поиск в интернете"), ("fetch_url", "открытие веб-страниц"),
                ("write_file", "запись файлов"), ("run_command", "команды")) if n in off) + \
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


async def run_turn(chat, s, emit, cancel):
    """Mutates chat['messages'] in place. emit(dict) sends an event to the UI."""
    schemas, dispatch = build_tools(s)
    limit = int(s["tool_result_max_chars"])
    for _ in range(int(s["max_tool_rounds"])):
        msgs = [{"role": "system", "content": system_prompt(s)}] + chat["messages"]
        a = {"role": "assistant", "content": "", "tool_calls": []}
        chat["messages"].append(a)
        emit({"type": "assistant_start"})
        try:
            async for kind, val in providers.stream(msgs, schemas, s):
                if cancel.is_set():
                    break
                if kind == "text":
                    a["content"] += val
                    emit({"type": "text", "text": val})
                elif kind == "thinking":
                    pass  # reasoning is neither shown nor stored
                elif kind == "usage":
                    # how full the context window is: everything sent + the reply = next request's size
                    local = not s["model"].startswith(providers.API_PREFIX)
                    chat["usage"] = {"tokens": val["prompt"] + val["completion"],
                                     "ctx": int(s["num_ctx"]) if local else None}
                    emit({"type": "usage", **chat["usage"]})
                elif kind == "tool_calls":
                    a["tool_calls"].extend(val)
        except Exception as e:
            emit({"type": "error", "text": f"{type(e).__name__}: {e}"})
            return
        if not a["tool_calls"]:
            a.pop("tool_calls")
        if cancel.is_set() or not a.get("tool_calls"):
            return

        for tc in a["tool_calls"]:
            name = tc["function"]["name"]
            try:
                args = json.loads(tc["function"]["arguments"] or "{}")
            except json.JSONDecodeError:
                args = {}
            emit({"type": "tool_start", "id": tc["id"], "name": name, "args": args})
            if cancel.is_set():
                result = "Отменено пользователем."
            elif name not in dispatch:
                result = f"Инструмент '{name}' недоступен."
            else:
                try:
                    result = str(await dispatch[name](args))
                except TypeError as e:
                    result = f"Неверные аргументы: {e}"
                except Exception as e:
                    result = f"Ошибка: {type(e).__name__}: {e}"
                    traceback.print_exc()
            if len(result) > limit:
                result = result[:limit] + f"\n\n[...обрезано, всего {len(result)} символов]"
            chat["messages"].append({"role": "tool", "tool_call_id": tc["id"], "name": name, "content": result})
            emit({"type": "tool_end", "id": tc["id"], "result": result})
    emit({"type": "error", "text": "Достигнут лимит шагов с инструментами (max_tool_rounds)."})
