"""HTTP API + static UI."""
import asyncio
import json
import os
import secrets
import time
import uuid
from contextlib import asynccontextmanager
from html import escape

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import update
from .chat import agent, documents, mcp_manager, memory, skills, titles
from .generate import media, media_tools
from .models import catalog, engine, models_manager, providers
from .system import setup, sysmon, tor
from .config import (CHATS, MCP_FILE, MCP_SERVERS, ROOT, SKILLS, load_mcp_config, load_settings, save_mcp_config,
                     save_settings, write_text)
from .chat.mcp_manager import manager

STATIC = ROOT / "static"
running: dict[str, asyncio.Event] = {}
open_chats: dict[str, dict] = {}  # chats whose answer is being written: on disk they are older
models_manager.opening = agent.opening


@asynccontextmanager
async def lifespan(app):
    skills.settle()
    documents.sweep()
    asyncio.create_task(manager.reload())
    models_manager.busy = lambda: bool(running)
    asyncio.create_task(models_manager.maintenance_loop())
    if not os.environ.get("ORIN_NO_MAINTENANCE"):
        asyncio.create_task(update.check_loop(load_settings))
    if (load_settings().get("proxy") or "").strip().lower() == "tor":
        tor.start()
    yield
    try:
        await asyncio.wait_for(models_manager.unload_session(), 4)
    except Exception:
        pass
    tor.stop()
    await manager.shutdown()


app = FastAPI(lifespan=lifespan)


KEY = secrets.token_urlsafe(24)  # new on every start, given only to our own page


@app.middleware("http")
async def guard(request, call_next):
    """Only Efia's page may use the API. Without this any website open in the browser could send commands to this port
    (and MCP settings can start programs), and the model could read the settings with fetch_url."""
    host = request.headers.get("host", "")
    name, _, port = host.rpartition(":")
    path, cookie = request.url.path, f"efia_{port}"
    if name not in ("127.0.0.1", "localhost"):  # a foreign domain pointed at this computer
        return JSONResponse({"detail": "forbidden"}, 403)
    if path.startswith("/api/"):
        origin = request.headers.get("origin")
        if not secrets.compare_digest(request.cookies.get(cookie, ""), KEY) or origin and origin != f"http://{host}":
            return JSONResponse({"detail": "Страница устарела: обновите её"}, 403)
    resp = await call_next(request)
    if path == "/" or path.startswith("/static"):
        resp.headers["Cache-Control"] = "no-cache"
    if path == "/":
        resp.set_cookie(cookie, KEY, httponly=True, samesite="strict")
    return resp


app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
def index():
    s = load_settings()  # written into the page: no flash of the wrong theme or of the hidden sidebar
    theme = s["theme"] if s["theme"] in ("light", "dark") else "system"
    page = (STATIC / "index.html").read_text("utf-8").replace("{{theme}}", theme).replace("{{version}}", escape(update.state["version"]))
    return HTMLResponse(page.replace("{{sidebar}}", "" if s["sidebar"] else "no-side"))


@app.get("/api/update")
def update_info():
    return update.info()


@app.post("/api/update/check")
async def update_check():
    try:
        return await update.check(load_settings())
    except RuntimeError as e:
        raise HTTPException(502, str(e))


@app.post("/api/update/install")
async def update_install():
    if running:
        raise HTTPException(409, "Дождитесь конца ответа")
    asyncio.create_task(update.install(load_settings(), CHATS.parent))
    await asyncio.sleep(0)
    return update.info()


# ---------------------------------------------------------------- settings / models
@app.get("/api/settings")
def get_settings():
    return load_settings()


@app.post("/api/settings")
async def post_settings(req: Request):
    s = save_settings(await req.json())
    if (s.get("proxy") or "").strip().lower() == "tor":
        tor.start()
    else:
        tor.stop()
    return s


@app.post("/api/models/activate")
async def activate_model(req: Request):
    """The user switched chat/model: free memory held by the previous model, warm up this one."""
    if running:
        return {"ok": False, "busy": True}
    return await models_manager.activate((await req.json()).get("model", ""))


@app.get("/api/setup")
async def setup_status():
    return await setup.status()


@app.post("/api/setup")
async def setup_start():
    setup.start()
    return {"ok": True}


# ---------------------------------------------------------------- pictures and video
@app.get("/api/media")
def media_status():
    return media.status()


def _pack(pack):
    if pack not in media.NAMES:
        raise HTTPException(404, "unknown")
    return pack


@app.post("/api/media/{pack}/install")
async def media_install(pack: str):
    if not media.engine_kind():
        raise HTTPException(400, "На этом компьютере генерация не поддерживается")
    media.install(_pack(pack))
    return {"ok": True}


@app.post("/api/media/{pack}/cancel")
async def media_cancel(pack: str):
    media.cancel_install(_pack(pack))
    return {"ok": True}


@app.delete("/api/media/{pack}")
async def media_remove(pack: str):
    if running:
        raise HTTPException(400, "Дождитесь конца ответа")
    await asyncio.to_thread(media.remove, _pack(pack))
    return {"ok": True}


@app.get("/api/generated/{name}")
def generated(name: str):
    p = media_tools.path_of(name)
    if not p:
        raise HTTPException(404, "Файл не найден")
    return FileResponse(p)


@app.post("/api/generated/{name}/save")
def save_generated(name: str):
    """Copies a picture or video to Downloads."""
    import shutil
    from pathlib import Path
    p = media_tools.path_of(name)
    if not p:
        raise HTTPException(404, "Файл не найден")
    folder = Path.home() / "Downloads"
    folder.mkdir(exist_ok=True)
    return {"path": str(shutil.copy2(p, folder / f"Efia-{p.name}"))}


@app.get("/api/system")
async def system():
    return await sysmon.snapshot(load_settings()["base_url"])


@app.get("/api/tor")
def tor_status():
    return tor.status()


@app.get("/api/proxy")
async def proxy_status():
    """Is the chosen proxy really there? state: off, downloading, starting, ready or error."""
    from .chat.builtin_tools import proxy_of
    s = load_settings()
    if (s.get("proxy") or "").strip().lower() == "tor":
        return {**tor.status(), "tor": True}
    url = proxy_of(s)
    if not url:
        return {"state": "off"}
    try:
        u = httpx.URL(url)
        _, w = await asyncio.wait_for(asyncio.open_connection(u.host, u.port or (443 if u.scheme == "https" else 1080 if "socks" in u.scheme else 80)), 6)
        w.close()
        return {"state": "ready"}
    except Exception as e:
        return {"state": "error", "detail": type(e).__name__}


@app.post("/api/tor")
async def tor_again():
    if (load_settings().get("proxy") or "").strip().lower() == "tor":
        tor.start()
    return tor.status()


@app.get("/api/models")
async def models():
    """All models: Ollama and the other providers (OpenAI-compatible, on this computer or on the internet)."""
    s = load_settings()
    out, errors = [], []
    local, api = await asyncio.gather(models_manager.list_models(s), providers.list_api_models(s),
                                      return_exceptions=True)
    if isinstance(local, Exception):
        errors.append(f"Ollama: {type(local).__name__}: {local}")
    else:
        out += [{"id": m["name"], "source": "local", "summary": m["summary"], "tags": m["tags"],
                 "params": m["params"], "size": m["size"], "vision": m["vision"], "same_as": m.get("same_as")} for m in local]
    from .models.model_traits import describe
    for p, found in api:
        if isinstance(found, Exception):
            errors.append(f"{p['name']}: {type(found).__name__}: {found}")
            continue
        src = "server" if providers.is_local(p["url"]) else "api"
        out += [{"id": f"{providers.API_PREFIX}{p['id']}::{i}", "source": src, "provider": p["name"], **describe(i)} for i in found]
    return {"models": out, "error": "; ".join(errors) if errors and not out else ""}


@app.get("/api/providers/detect")
async def providers_detect():
    return await providers.detect()


@app.post("/api/providers/check")
async def providers_check(req: Request):
    """Does the address and key typed in the settings work?"""
    p = await req.json()
    try:
        return {"ok": True, "models": await providers.check(p)}
    except Exception as e:
        return {"ok": False, "error": (str(e) or type(e).__name__)[:300]}


@app.post("/api/proxy/check")
async def proxy_check(req: Request):
    """Which IP do websites see? Asks check.torproject.org through the proxy typed in the field."""
    from .chat.builtin_tools import web_client
    b = await req.json()
    from .chat.builtin_tools import tor_wait
    s = {**load_settings(), "proxy": b.get("proxy", "")}
    if err := await tor_wait(s, 120):
        return {"ok": False, "error": err, "raw": True}
    try:
        async with web_client(s, 25) as c:
            r = await c.get("https://check.torproject.org/api/ip")
            d = r.json()
        return {"ok": True, "ip": d.get("IP"), "tor": bool(d.get("IsTor")), "proxied": bool(s["proxy"].strip())}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}


@app.get("/api/catalog")
async def get_catalog(force: bool = False):
    installed = []
    try:
        installed = [m["name"] for m in await models_manager.list_models()]
    except Exception:
        pass
    return await catalog.suggestions(installed, force)


@app.get("/api/catalog/notice")
async def catalog_notice():
    if not load_settings().get("suggest_models"):
        return {"items": []}
    try:
        installed = [m["name"] for m in await models_manager.list_models()]
        return {"items": await catalog.notice(installed)}
    except Exception:
        return {"items": []}


@app.post("/api/catalog/seen")
def catalog_seen():
    catalog.mark_seen()
    return {"ok": True}


# ---------------------------------------------------------------- Ollama models
@app.get("/api/ollama/engine")
async def ollama_engine(arch: str = ""):
    """Would a newer Ollama help to run a model of this format?"""
    st = await setup.status()
    return {**await engine.check(arch), "ollama": st["ollama"], "can_install": st["can_install"], "command": st["command"], "job": st["job"]}


@app.post("/api/ollama/update")
async def ollama_update():
    if running:
        raise HTTPException(409, "Дождитесь конца ответа")
    if any(j.get("status") in ("queued", "pulling") for j in models_manager.jobs.values()):
        raise HTTPException(409, "Дождитесь окончания загрузки модели")
    if (await setup.status())["ollama"] == "remote":
        raise HTTPException(400, "Обновите Ollama на том компьютере, где она работает")
    setup.start(update=True)
    return {"ok": True}


@app.get("/api/ollama/models")
async def ollama_models():
    s = load_settings()
    try:
        models = await models_manager.list_models(s)
    except Exception as e:
        return {"models": [], "error": f"{type(e).__name__}: {e}", "log": models_manager.recent_log()}
    # downloads of models not installed yet
    pending = [{"name": n, "job": j} for n, j in models_manager.jobs.items()
               if n not in {m["name"] for m in models} and j.get("status") in ("queued", "pulling", "error")]
    return {"models": models, "pending": pending, "log": models_manager.recent_log()}


@app.post("/api/ollama/pull")
async def ollama_pull(req: Request):
    name = (await req.json()).get("name", "").strip()
    if not name:
        raise HTTPException(400, "Нужно имя модели")
    asyncio.create_task(models_manager.pull_model(name))
    return {"ok": True}


@app.post("/api/ollama/delete")
async def ollama_delete(req: Request):
    name = (await req.json()).get("name", "")
    if any(c.get("model") == name for c in open_chats.values()):
        raise HTTPException(409, "Эта модель сейчас отвечает. Дождитесь конца ответа")
    s = load_settings()
    try:
        await models_manager.unload([name], s)
        await models_manager.delete_model(name, s)
        if name == s.get("model"):  # another one becomes the default, if there is any
            save_settings({"model": ""})
            await models_manager.list_models(load_settings())
    except Exception as e:
        raise HTTPException(400, str(e))
    return {"ok": True}


@app.post("/api/ollama/maintenance")
async def ollama_maintenance():
    asyncio.create_task(models_manager.maintenance(force=True))
    return {"ok": True}


# ---------------------------------------------------------------- MCP / skills
@app.get("/api/mcp")
def mcp_status():
    cfg = load_mcp_config()
    return {"error": cfg.pop("error", None), "config": cfg, "path": str(MCP_FILE), "servers": manager.status()}


@app.post("/api/mcp")
async def mcp_save(req: Request):
    try:
        save_mcp_config(await req.json())
    except Exception as e:
        raise HTTPException(400, str(e))
    await manager.reload()
    return mcp_status()


@app.post("/api/mcp/new")
async def mcp_new(req: Request):
    """A server of the user's own, from a template."""
    try:
        name = mcp_manager.create_own((await req.json()).get("name", ""))
    except ValueError as e:
        raise HTTPException(400, str(e))
    await manager.reload()
    return {**mcp_status(), "name": name}


def _code(name):
    p = mcp_manager.code_path(name)
    if not p:
        raise HTTPException(404, "Сервер не найден")
    return p


@app.get("/api/mcp/code/{name}")
def mcp_code(name: str):
    p = _code(name)
    return {"code": p.read_text("utf-8") if p.exists() else mcp_manager.TEMPLATE.replace("NAME", name), "path": str(p)}


@app.post("/api/mcp/code/{name}")
async def mcp_code_save(name: str, req: Request):
    p, code = _code(name), (await req.json()).get("code", "")
    try:
        compile(code, p.name, "exec")
    except (SyntaxError, ValueError) as e:
        raise HTTPException(400, f"Ошибка в коде, строка {getattr(e, 'lineno', None) or '?'}: {getattr(e, 'msg', e)}")
    MCP_SERVERS.mkdir(parents=True, exist_ok=True)
    write_text(p, code)
    await manager.reload()
    return mcp_status()


@app.post("/api/mcp/reload")
async def mcp_reload():
    await manager.reload()
    return mcp_status()


@app.get("/api/skills")
def get_skills():
    return {"skills": skills.list_skills(include_disabled=True), "path": str(SKILLS)}


@app.get("/api/skills/{name}")
def get_skill_raw(name: str):
    d = skills.raw(name)
    if not d:
        raise HTTPException(404, "Скилл не найден")
    return d


@app.post("/api/skills")
async def save_skill(req: Request):
    b = await req.json()
    try:
        name = skills.save(b.get("name", ""), b.get("description", ""), b.get("body", ""), b.get("old_name"))
    except (ValueError, OSError) as e:
        raise HTTPException(400, str(e))
    return {"name": name}


@app.post("/api/skills/import")
async def import_skill(req: Request):
    b = await req.json()
    try:
        return {"names": skills.import_file(b.get("filename", ""), b.get("data", ""), bool(b.get("replace")))}
    except skills.Exists as e:
        return {"exists": str(e)}
    except Exception as e:
        raise HTTPException(400, f"Не удалось импортировать: {e}")


@app.post("/api/skills/{name}/toggle")
async def toggle_skill(name: str, req: Request):
    on = (await req.json()).get("enabled", True)
    off = set(load_settings().get("disabled_skills", []))
    off.discard(name) if on else off.add(name)
    save_settings({"disabled_skills": sorted(off)})
    return {"ok": True}


@app.delete("/api/skills/{name}")
def delete_skill(name: str):
    try:
        skills.delete(name)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True}


@app.post("/api/skills/{name}/copy")
def copy_skill(name: str):
    try:
        return {"name": skills.copy(name)}
    except (ValueError, OSError) as e:
        raise HTTPException(400, str(e))


# ---------------------------------------------------------------- memory
MEMORY_SAYS = {"empty": "Напишите, что запомнить", "long": f"Слишком длинно: до {memory.MAX_FACT} символов",
               "secret": "Похоже на пароль, ключ или номер карты. Такое Efia не хранит",
               "full": "Память заполнена. Удалите что-нибудь ненужное"}


def _memory(fn, *a):
    try:
        return fn(*a)
    except memory.Refused as e:
        raise HTTPException(400, MEMORY_SAYS[str(e)])


@app.get("/api/memory")
def get_memory():
    return {"items": memory.items(), "on": load_settings()["memory"]}


@app.post("/api/memory")
async def add_memory(req: Request):
    return _memory(memory.add, (await req.json()).get("text"))[0]


@app.put("/api/memory/{mid}")
async def change_memory(mid: int, req: Request):
    item = _memory(memory.change, mid, (await req.json()).get("text"))
    if not item:
        raise HTTPException(404, "Этой записи уже нет")
    return item


@app.delete("/api/memory/{mid}")
def delete_memory(mid: int):
    memory.remove(mid)
    return {"ok": True}


@app.delete("/api/memory")
def clear_memory():
    memory.clear()
    return {"ok": True}


@app.post("/api/chats/{cid}/note")
async def answer_note(cid: str, req: Request):
    """A button under what the model did in the chat: take a note back, save a drafted skill or not.
    The chat keeps the choice, and the model learns about it."""
    b = await req.json()
    chat = open_chats.get(cid) or _load(cid)  # an answer may be running: it saves its own copy at the end
    m = next((m for m in chat["messages"] if m.get("tool_call_id") == b.get("id")), None)
    notes = m and (m.get("memory") or [m.get("draft")]) or []
    n = b.get("n") or 0
    note = notes[n] if isinstance(n, int) and 0 <= n < len(notes) else None
    if not note or note.get("state"):
        raise HTTPException(409, "Это уже решено")
    if m.get("memory"):
        if not _memory(memory.undo, note):
            raise HTTPException(409, "Эта запись с тех пор изменилась. Посмотрите в Настройки → Память")
        note["state"] = "undone"
        m["content"] = "\n".join([x for x in m["content"].split("\n") if not x.endswith(note["text"])] +
                                 [f"The user took this change of the memory back, do not make it again: {note['text']}"])
    elif b.get("save"):
        try:
            name = skills.accept(note)
        except (ValueError, OSError) as e:
            raise HTTPException(400, str(e))
        note["state"], m["content"] = "saved", f"The user saved the skill '{name}'."
    else:
        note["state"], m["content"] = "dropped", "The user did not save this draft."
    if cid not in open_chats:
        _write(chat)
    return {"state": note["state"]}


# ---------------------------------------------------------------- chats
def _path(cid):
    if not cid.replace("-", "").isalnum():
        raise HTTPException(400, "bad id")
    return CHATS / f"{cid}.json"


def _load(cid):
    p = _path(cid)
    if not p.exists():
        raise HTTPException(404, "chat not found")
    return json.loads(p.read_text("utf-8"))


def _write(chat):
    write_text(_path(chat["id"]), json.dumps(chat, ensure_ascii=False))


def _save(chat):
    chat["updated"] = time.time()
    _write(chat)


def _save_answer(chat):
    """After an answer: keep what changed on disk meanwhile (renamed, pinned, titled, deleted)."""
    try:
        disk = _load(chat["id"])
    except HTTPException:
        return  # deleted while the model was writing
    chat.update({k: disk[k] for k in ("title", "renamed", "pinned", "titled") if k in disk})
    _save(chat)


title_task: asyncio.Task | None = None


async def _make_title(cid, chat, s):
    """Names the chat by its meaning while the model is still in memory."""
    if not titles.due(chat) or not s["model"].startswith(providers.API_PREFIX) and not await _loaded(s):
        return
    title = await titles.make(chat, s)
    try:
        disk = _load(cid)
    except HTTPException:
        return
    if title and not disk.get("renamed"):
        disk["title"], disk["titled"] = title, titles.users(chat)
        _write(disk)
    if not s["model"].startswith(providers.API_PREFIX):
        await models_manager.reread(chat, s)


@app.get("/api/chats")
def list_chats(q: str = ""):
    """All chats; with q: only those whose title or messages contain it (case-insensitive)."""
    out, q = [], q.strip().casefold()
    for p in CHATS.glob("*.json"):
        try:
            c = json.loads(p.read_text("utf-8"))
            item = {"id": c["id"], "title": c.get("title", ""), "updated": c.get("updated", 0),
                    "pinned": c.get("pinned", 0)}
            if q:
                if q in item["title"].casefold():
                    item["snippet"] = ""
                else:
                    hit = next((m.get("content") or "" for m in c.get("messages", [])
                                if m.get("role") in ("user", "assistant") and q in (m.get("content") or "").casefold()), None)
                    if hit is None:
                        continue
                    i = hit.casefold().index(q)
                    item["snippet"] = ("…" if i > 30 else "") + hit[max(0, i - 30):i + 60].replace("\n", " ")
            out.append(item)
        except Exception:
            pass
    # pinned first (in the order they were pinned), then the most recent
    return sorted(out, key=lambda c: (not c["pinned"], c["pinned"] or 0, -c["updated"]))


@app.post("/api/chats/{cid}/export")
def export_chat(cid: str):
    """Saves the chat as Markdown into Downloads and returns the path."""
    import re
    from pathlib import Path
    c = _load(cid)
    you = {"ru": "Вы", "uk": "Ви"}.get(load_settings().get("language"), "You")
    lines = [f"# {c.get('title') or 'Chat'}", ""]
    for m in c["messages"]:
        if m["role"] == "user":
            lines += [f"## {you}", "", m.get("content") or "", ""]
            seen = [v["name"] for v in m.get("videos") or []]
            pics = len(m.get("images") or []) - sum(len(v["times"]) for v in m.get("videos") or [])
            docs = m.get("documents") or []
            pics -= sum(len(d["shown"]) for d in docs)
            seen += [d["name"] for d in docs]
            if seen or pics:
                lines += ["*[" + ", ".join(seen + ([f"{pics} image(s)"] if pics else [])) + "]*", ""]
        elif m.get("media"):
            lines += [f"![{m['media']['type']}]({(media.OUT / m['media']['file']).as_uri()})", ""]
        elif m["role"] == "assistant" and (m.get("content") or "").strip():
            lines += [f"## {c.get('model') or 'Efia'}", "", m["content"].strip(), ""]
    folder = Path.home() / "Downloads"
    folder.mkdir(exist_ok=True)
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", c.get("title") or "chat").strip()[:60] or "chat"
    path = folder / f"{name}.md"
    n = 2
    while path.exists():
        path = folder / f"{name} ({n}).md"
        n += 1
    path.write_text("\n".join(lines), "utf-8")
    return {"path": str(path)}


@app.post("/api/open-folder")
async def open_folder(req: Request):
    """Shows a file we created in Explorer / Finder."""
    import os
    import subprocess
    import sys
    from pathlib import Path
    p = Path((await req.json()).get("path", ""))
    if p.exists() and p.parent in (Path.home() / "Downloads", MCP_SERVERS, SKILLS):
        cmd = {"win32": ["explorer", "/select,", str(p)], "darwin": ["open", "-R", str(p)]}
        subprocess.Popen(cmd.get(sys.platform, ["xdg-open", str(p.parent)]))
    return {"ok": True}


@app.patch("/api/chats/{cid}")
async def edit_chat(cid: str, req: Request):
    """Rename or pin/unpin, without moving the chat up in the list."""
    b = await req.json()
    chat = _load(cid)
    if "title" in b:
        title = " ".join(str(b["title"]).split())[:120]
        if not title:
            raise HTTPException(400, "Пустое название")
        chat["title"] = title
        chat["renamed"] = True
    if "pinned" in b:
        chat["pinned"] = time.time() if b["pinned"] else 0
    _write(chat)
    return {"ok": True}


@app.post("/api/chats")
def new_chat():
    c = {"id": uuid.uuid4().hex[:16], "title": "Новый чат", "messages": [], "created": time.time()}
    _save(c)
    return c


@app.get("/api/chats/{cid}")
def get_chat(cid: str):
    return _load(cid)


@app.delete("/api/chats/{cid}")
async def del_chat(cid: str):  # async: an asyncio.Event may only be set from the event loop
    if cid in running:
        running[cid].set()
    try:
        msgs = _load(cid)["messages"]
        media_tools.delete_files(msgs)
        documents.delete(msgs)
    except Exception:
        pass
    _path(cid).unlink(missing_ok=True)
    return {"ok": True}


@app.post("/api/chats/{cid}/stop")
def stop(cid: str):
    if cid in running:
        running[cid].set()
    return {"ok": True}


async def _loaded(s):
    """Is the model already in memory? (If not, the first answer waits for it to load.)"""
    try:
        import httpx
        async with httpx.AsyncClient(timeout=3) as c:
            r = await c.get(s["base_url"].rstrip("/").removesuffix("/v1") + "/api/ps")
            return any(m.get("name") == s["model"] or m.get("model") == s["model"] for m in r.json().get("models", []))
    except Exception:
        return True


@app.post("/api/chats/{cid}/without-tor")
def without_tor(cid: str):
    """The button in the chat while Tor is not connected: this one answer goes online directly."""
    if cid not in running:
        raise HTTPException(409, "no answer is being written")
    agent.without_tor.add(cid)
    return {"ok": True}


@app.post("/api/documents")
async def add_document(req: Request, name: str = ""):
    """A document is attached: its text is taken out here, the message later names it by id."""
    documents.NEW.mkdir(parents=True, exist_ok=True)
    path, size = documents.NEW / f"{uuid.uuid4().hex}.part", 0
    try:
        with open(path, "wb") as f:
            async for chunk in req.stream():
                size += len(chunk)
                if size > documents.MAX_FILE:
                    raise documents.Refused("big")
                f.write(chunk)
        task = asyncio.ensure_future(documents.add(name, path))
        while not (await asyncio.wait({task}, timeout=0.5))[0]:
            if await req.is_disconnected():  # the person has taken the file away
                task.cancel()
        return await task
    except documents.Refused as e:
        raise HTTPException(400, documents.WHY[str(e)])
    except asyncio.CancelledError:
        raise HTTPException(400, "cancelled")
    finally:
        path.unlink(missing_ok=True)


@app.get("/api/documents/{doc_id}/{page}.png")
def document_scan(doc_id: str, page: int):
    p = documents.scan(doc_id, page)
    if not p:
        raise HTTPException(404)
    return FileResponse(p)


@app.delete("/api/documents/{doc_id}")
def discard_document(doc_id: str):
    documents.discard(doc_id)
    return {"ok": True}


@app.post("/api/chats/{cid}/send")
async def send(cid: str, req: Request):
    global title_task
    body = await req.json()
    chat = _load(cid)
    if cid in running:
        raise HTTPException(409, "Дождитесь конца ответа")
    if title_task and not title_task.done():
        title_task.cancel()  # the user's message goes first; the title is made after the next answer
    direct = body.get("direct")
    if direct and direct.get("name") not in media_tools.SCHEMAS:
        raise HTTPException(400, "bad tool")
    s = load_settings()
    if body.get("model"):
        s["model"] = body["model"]
    if not s["model"]:
        raise HTTPException(400, "Не выбрана модель")
    if isinstance(body.get("edit_user"), int):
        # the user edited their k-th message: the chat continues from there, later messages are dropped
        users = [i for i, m in enumerate(chat["messages"]) if m["role"] == "user"]
        if 0 <= body["edit_user"] < len(users):
            gone = chat["messages"][users[body["edit_user"]]:]
            media_tools.delete_files(gone)
            documents.delete(gone, keep=[d.get("id") for d in body.get("documents") or []])
            del chat["messages"][users[body["edit_user"]]:]
    if direct:
        pass
    elif body.get("regenerate"):
        # answer the k-th message of the user again (by default the last): everything after it is dropped,
        # except the skills the user called with it
        users = [i for i, m in enumerate(chat["messages"]) if m["role"] == "user"]
        if not users:
            raise HTTPException(400, "В чате нет вопроса")
        k = body.get("regenerate_user")
        end = users[k if isinstance(k, int) and 0 <= k < len(users) else -1] + 1
        msgs = chat["messages"]
        while end + 1 < len(msgs) and (msgs[end].get("tool_calls") or [{}])[0].get("id", "").startswith("call_skill_"):
            end += 2
        media_tools.delete_files(msgs[end:])
        documents.delete(msgs[end:])
        del msgs[end:]
    else:
        msg = {"role": "user", "content": body.get("content", "")}
        if body.get("images"):
            msg["images"] = body["images"]
            if body.get("videos"):  # [{name, duration, start, times}]: which of the images are frames of a video
                msg["videos"] = body["videos"]
        if docs := documents.attach(body.get("documents"), len(msg.get("images") or [])):
            msg["documents"] = docs
        chat["messages"].append(msg)
        # skills the user called with /name (or named): load them up front, like Claude does,
        # recorded as a normal use_skill step so the chat shows it and the model sees it
        loaded = {m.get("content", "").split("\n", 1)[0] for m in chat["messages"] if m.get("name") == "use_skill"}
        for name in dict.fromkeys((body.get("skills") or []) + skills.mentioned(msg["content"])):
            if loaded & {f"# Skill: {name}", f"# Скилл: {name}"}:  # the second: chats made by older versions
                continue
            cid_ = "call_skill_" + uuid.uuid4().hex[:8]
            chat["messages"].append({"role": "assistant", "content": "", "tool_calls": [{
                "id": cid_, "type": "function",
                "function": {"name": "use_skill", "arguments": json.dumps({"name": name}, ensure_ascii=False)}}]})
            chat["messages"].append({"role": "tool", "tool_call_id": cid_, "name": "use_skill",
                                     "content": skills.get_skill(name)})
    if chat.get("title") in ("", "Новый чат") and chat["messages"]:
        chat["title"] = titles.fallback(chat["messages"][0].get("content") or next((d["name"] for d in documents.of(chat["messages"][:1])), "")) or "Новый чат"
    chat["model"] = s["model"]
    _save(chat)
    if not s["model"].startswith(providers.API_PREFIX):
        models_manager.mark_used(s["model"])

    q: asyncio.Queue = asyncio.Queue()
    cancel = asyncio.Event()
    running[cid] = cancel
    open_chats[cid] = chat

    async def work():
        t0 = time.time()
        start = len(chat["messages"])
        try:
            if direct:
                await agent.run_direct(chat, s, q.put_nowait, cancel, direct["name"], direct.get("args") or {})
                return
            if not s["model"].startswith(providers.API_PREFIX) and not await _loaded(s):
                q.put_nowait({"type": "status", "phase": "loading"})  # cold start: the UI says so
            # a picture unloads the chat model: name the chat before that
            await agent.run_turn(chat, s, q.put_nowait, cancel, lambda: _make_title(cid, chat, s))
        except Exception as e:
            q.put_nowait({"type": "error", "text": f"{type(e).__name__}: {e}"})
        finally:
            secs = round(time.time() - t0, 1)
            by = media.NAMES[media_tools.pack_for(direct["name"], direct.get("args") or {})] if direct else s["model"]
            answers = [m for m in chat["messages"][start:] if m["role"] == "assistant"]
            if answers:
                answers[-1]["meta"] = {"seconds": secs, "model": by}
                if chat.get("_tps"):
                    answers[-1]["meta"]["tps"] = chat["_tps"]
            chat.pop("_tps", None)
            _save_answer(chat)
            running.pop(cid, None)
            open_chats.pop(cid, None)
            agent.without_tor.discard(cid)
            pending = not direct and any(m.get("content") or m.get("tool_calls") for m in answers) and titles.due(chat)
            if pending:
                global title_task
                title_task = asyncio.create_task(_make_title(cid, chat, s))
            q.put_nowait({"type": "done", "title": chat["title"], "title_pending": pending, "seconds": secs, "model": by,
                          "tps": (answers[-1].get("meta") or {}).get("tps") if answers else None})

    task = asyncio.create_task(work())

    async def events():
        try:
            while True:
                ev = await q.get()
                yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
                if ev["type"] == "done":
                    break
        finally:
            cancel.set()  # client went away -> stop generating; work() still saves the chat

    return StreamingResponse(events(), media_type="text/event-stream")
