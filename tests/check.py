"""Checks of the server part without real models: a fake Ollama answers instead. Takes about half a minute.

    .venv/Scripts/python tests/check.py      (Windows)
    .venv/bin/python tests/check.py          (Mac)

Uses its own temporary data folder; data/ is not touched.
"""
import asyncio
import base64
import io
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
seen = []     # bodies of /api/chat requests
script = []   # answers to give next: str, {"tool": name, "args": {...}} or {"error": text}
PIC = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="


class FakeOllama(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, *objs):
        self.send_response(200)
        self.end_headers()
        for o in objs:
            self.wfile.write(json.dumps(o).encode() + b"\n")

    def do_GET(self):
        if self.path == "/api/version":
            return self._send({"version": "9.1.0"})
        models = [{"name": n, "digest": n * 3, "size": s, "details": {"parameter_size": "8B"}} for n, s in (("blind:8b", 5e9), ("eyes:8b", 6e9))]
        self._send({"models": models if self.path == "/api/tags" else []})

    def do_DELETE(self):
        self.rfile.read(int(self.headers.get("content-length") or 0))
        self._send({})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if self.path == "/api/show":
            return self._send({"capabilities": ["completion", "tools"] + (["vision"] if "eyes" in body["model"] else [])})
        if self.path != "/api/chat":
            return self._send({})
        if "short title" in body["messages"][0]["content"]:
            return self._send({"message": {"content": "A title"}}, {"done": True})
        seen.append(body)
        if body["messages"][-1]["content"] == "wait":
            time.sleep(3)
            return self._send({"message": {"content": "late"}}, {"done": True})  # stopped long ago: must not take an answer meant for a later check
        a = script.pop(0) if script else "ok"
        if isinstance(a, dict) and "error" in a:
            return self._send({"error": a["error"]})
        if isinstance(a, dict):
            return self._send({"message": {"tool_calls": [{"function": {"name": a["tool"], "arguments": a["args"]}}]}}, {"done": True, "eval_count": 1})
        self._send({"message": {"content": a}}, {"done": True, "prompt_eval_count": 10, "eval_count": 5})


def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# a bare server that gives its tools in two pages
PAGED = '''
import json, sys
for line in sys.stdin:
    m = json.loads(line)
    if "id" not in m:
        continue
    tool = lambda n: {"name": n, "inputSchema": {"type": "object"}}
    if m["method"] == "initialize":
        r = {"protocolVersion": m["params"]["protocolVersion"], "capabilities": {"tools": {}}, "serverInfo": {"name": "p", "version": "1"}}
    elif m["method"] == "tools/list":
        r = {"tools": [tool("t2")]} if (m.get("params") or {}).get("cursor") else {"tools": [tool("t1")], "nextCursor": "x"}
    else:
        r = {}
    print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": r}), flush=True)
'''

failed = []


async def survives_drops():
    """Breaks connections before they are accepted. Without app/system/winloop.py Python stops listening within a few hundred."""
    async def answer(r, w):
        try:
            await r.read(1)
            w.write(b"x")
            await w.drain()
        except OSError:
            pass
        w.close()
    asyncio.get_running_loop().set_exception_handler(lambda *_: None)
    server = await asyncio.start_server(answer, "127.0.0.1", 0)
    where = server.sockets[0].getsockname()

    def drop():
        for _ in range(300):
            with socket.socket() as k:
                k.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("hh", 1, 0))
                try:
                    k.connect(where)
                except OSError:
                    return

    def alive():
        try:
            with socket.create_connection(where, 3) as k:
                k.sendall(b"a")
                return k.recv(1) == b"x"
        except OSError:
            return False
    await asyncio.gather(*[asyncio.to_thread(drop) for _ in range(6)])
    ok = await asyncio.to_thread(alive)
    server.close()
    return ok


def check(name, ok, info=""):
    print(("ok    " if ok else "FAIL  ") + name + ("" if ok else f"   {info}"))
    if not ok:
        failed.append(name)


def zip_of(files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, t in files.items():
            z.writestr(n, t)
    return base64.b64encode(b.getvalue()).decode()


def pdf(pages):
    """A PDF made by hand: a text is a page with this text, None is a scanned page (one picture)."""
    objs, kids = ["<< /Type /Catalog /Pages 2 0 R >>", "", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
                  "<< /Type /XObject /Subtype /Image /Width 2 /Height 2 /ColorSpace /DeviceGray /BitsPerComponent 8 /Length 4 >>\nstream\n\x10\x40\x80\x20\nendstream"], []
    for text in pages:
        lines = [text[i:i + 90] for i in range(0, len(text or ""), 90)]
        draw = "q 500 0 0 700 50 50 cm /I Do Q" if text is None else "BT /F 10 Tf 12 TL 40 780 Td " + " ".join(f"({x}) Tj T*" for x in lines) + " ET"
        objs.append(f"<< /Length {len(draw)} >>\nstream\n{draw}\nendstream")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents {len(objs)} 0 R /Resources << /Font << /F 3 0 R >> /XObject << /I 4 0 R >> >> >>")
        kids.append(f"{len(objs)} 0 R")
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out, at = "%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        at.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{x:010d} 00000 n \n" for x in at)
    return (out + f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF").encode("latin-1")


def docx(body):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                   + body + "</w:body></w:document>")
    return b.getvalue()


def main():
    fake = ThreadingHTTPServer(("127.0.0.1", 0), FakeOllama)
    threading.Thread(target=fake.serve_forever, daemon=True).start()
    data, p = Path(tempfile.mkdtemp(prefix="efia-check-")), port()
    (data / "settings.json").write_text(json.dumps({"base_url": f"http://127.0.0.1:{fake.server_port}", "model": "blind:8b"}))
    (data / "mcp.json").write_text("{broken")
    srv = subprocess.Popen([sys.executable, str(ROOT / "main.py"), "--server"],
                           env={**os.environ, "LOCALMIND_DATA": str(data), "LOCALMIND_PORT": str(p), "ORIN_NO_MAINTENANCE": "1", "PYTHONUTF8": "1"})
    url = f"http://127.0.0.1:{p}"
    c = httpx.Client(base_url=url, timeout=100)
    try:
        for _ in range(100):
            try:
                c.get("/")
                break
            except httpx.ConnectError:
                time.sleep(0.2)
        run(c, url, p, data)
    finally:
        srv.terminate()
        srv.wait(10)
    print(f"\n{len(failed)} failed: {failed}" if failed else "\nAll good")
    return bool(failed)


def run(c, url, p, data):
    def send(cid, **b):
        with c.stream("POST", f"/api/chats/{cid}/send", json={"model": "blind:8b", **b}) as r:
            if r.status_code != 200:
                r.read()
                return [{"type": "http", "code": r.status_code, "text": r.text}]
            return [json.loads(x[5:]) for x in r.iter_lines() if x.startswith("data:")]

    def new():
        return c.post("/api/chats").json()["id"]

    def chat(cid):
        return c.get(f"/api/chats/{cid}").json()

    # ---- only our page may use the API
    check("no cookie: refused", httpx.get(f"{url}/api/settings").status_code == 403)
    check("other website: refused", c.post("/api/settings", json={}, headers={"Origin": "http://evil.example"}).status_code == 403)
    check("other local page: refused", c.post("/api/settings", json={}, headers={"Origin": "http://127.0.0.1:1"}).status_code == 403)
    check("foreign host name: refused", c.get("/", headers={"Host": f"evil.example:{p}"}).status_code == 403)
    check("our page: allowed", c.get("/api/settings", headers={"Origin": url}).status_code == 200)

    # ---- chats
    cid = new()
    ev = send(cid, content="hi")
    check("answer", any(e.get("text") == "ok" for e in ev), ev)
    send(cid, content="second")
    send(cid, regenerate=True, regenerate_user=0)
    check("answer again in the middle", [m["role"] for m in chat(cid)["messages"]] == ["user", "assistant"], chat(cid)["messages"])
    script.append({"error": "boom"})
    send(cid, content="fail please")
    check("error is kept in the chat", chat(cid)["messages"][-1].get("error") == "boom", chat(cid)["messages"])
    send(cid, content="and now?")
    check("failed answer is not sent to the model", all(m["content"] or m.get("tool_calls") for m in seen[-1]["messages"]), seen[-1]["messages"])
    send(cid, content="edited", edit_user=0)
    check("edit drops what came later", len(chat(cid)["messages"]) == 2)
    cid = new()
    threading.Timer(1, lambda: c.delete(f"/api/chats/{cid}")).start()
    t = time.time()
    send(cid, content="wait")
    check("deleting a chat stops its answer for good", time.time() - t < 2.5 and c.get(f"/api/chats/{cid}").status_code == 404, time.time() - t)
    check("settings: empty numbers", (lambda s: s["num_ctx"] == 32768 and s["max_tool_rounds"] == 20)(c.post("/api/settings", json={"num_ctx": 0, "max_tool_rounds": 0}).json()))

    # ---- a pull request in a test copy
    code = ("import os; os.environ['EFIA_TEST'] = 'PR 7'; from app import update; update.state['latest'] = '99.0'; i = update.info(); "
            "print(i['version'].endswith(' · PR 7') and not i['available'])")
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "LOCALMIND_DATA": str(data / "pr"), "PYTHONUTF8": "1"})
    check("a test copy says so and does not update itself", r.stdout.strip() == "True", r.stdout + r.stderr)

    # ---- documents
    def put(name, data):
        return c.post("/api/documents", params={"name": name}, content=data)

    def given():  # the last question as the model got it
        return [m for m in seen[-1]["messages"] if m["role"] == "user"][-1]

    docs = data / "documents"
    cid = new()
    para = "<w:p><w:r><w:t>{}</w:t></w:r></w:p>"
    d = put("contract.pdf", pdf(["The rent is 950 euros", "The notice period is two months"])).json()
    w = put("Лист.docx", docx('<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Договір</w:t></w:r></w:p>' + para.format("Строк: 12 місяців")
            + "<w:p><w:r><w:delText>deleted words</w:delText></w:r></w:p><w:tbl><w:tr><w:tc>" + para.format("Price") + "</w:tc><w:tc>" + para.format("70")
            + "</w:tc></w:tr></w:tbl>")).json()
    x = put("old.txt", "Привет из старого файла".encode("cp1251")).json()
    ev = send(cid, content="What is the notice period?", documents=[{"id": i["id"]} for i in (d, w, x)])
    m, kept = given(), chat(cid)["messages"][0]["documents"]
    check("a document reaches the model", d["count"] == 2 and "--- Page 2 ---\nThe notice period is two months" in m["content"]
          and "# Договір\nСтрок: 12 місяців" in m["content"] and "| Price | 70 |" in m["content"] and "deleted words" not in m["content"]
          and "Привет из старого файла" in m["content"] and "What is the notice period?" in m["content"], m)
    check("the question stays as it was written", chat(cid)["messages"][0]["content"] == "What is the notice period?")
    check("the page is told how much was read", [i["given"] for i in kept] == [2, 1, 1] and any(e["type"] == "documents" for e in ev), kept)
    send(cid, content="And the rent?")
    first = [i for i in seen[-1]["messages"] if i["role"] == "user"][0]["content"]
    check("the document stays in the chat, word for word the same", first == m["content"])

    cid2 = new()
    long = put("long.pdf", pdf([f"Chapter {n}. " + "All about the sea and its tides. " * 90 + ("The password of the lighthouse is heron. " if n == 77 else "")
                                for n in range(1, 101)])).json()
    script.extend([{"tool": "search_document", "args": {"query": "lighthouse"}}, {"tool": "read_document", "args": {"page": 77}}, "heron"])
    send(cid2, content="Which word opens the lighthouse?", documents=[{"id": long["id"]}])
    k, got = chat(cid2)["messages"][0]["documents"][0], [i for i in seen[-1]["messages"] if i["role"] == "tool"]
    text = given()["content"]
    check("a long document fits the context", 5 < k["given"] < 60 and len(text) < 32768 / 2 * 4.5 and f"only pages 1-{k['given']} of 100 are given here" in text
          and f"--- Page {k['given'] + 1} ---" not in text, (k, len(text)))
    check("the model reads the rest of a document", "--- Page 77 ---" in got[0]["content"] and "lighthouse is heron" in got[0]["content"]
          and "Chapter 77." in got[1]["content"] and "continue from" in got[1]["content"], got)
    check("tools for documents only where there are documents", any(i["function"]["name"] == "read_document" for i in seen[-1]["tools"]))
    send(new(), content="hi")
    check("no document tools without documents", all(i["function"]["name"] != "read_document" for i in seen[-1]["tools"]))

    cid3 = new()
    s = put("scan.pdf", pdf([None, "A typed page with enough letters", None])).json()
    pic = c.get(f"/api/documents/{s['id']}/3.png")
    send(cid3, content="what is on it", images=[PIC, PIC, PIC], documents=[{"id": s["id"], "start": 1, "shown": [1, 3]}], model="eyes:8b")
    m = given()
    check("scanned pages go as pictures", s["scans"] == [1, 3] and pic.content[:8] == b"\x89PNG\r\n\x1a\n" and len(m["images"]) == 3
          and "Scanned pages 1, 3 are images 2-3" in m["content"] and "(no text: a scanned page)" in m["content"], (s, m["content"]))
    check("nothing is left of a sent file but its text", not list((docs / "new").glob("*")), list((docs / "new").glob("*")))

    bad = {"locked.docx": (b"\xd0\xcf\x11\xe0" + b"x" * 600, "парол"), "old.doc": (b"\xd0\xcf\x11\xe0" + b"x" * 600, ".docx или PDF"),
           "broken.pdf": (b"%PDF-1.4 nothing here", "повреждён"), "broken.docx": (b"PK\x03\x04 nothing", "повреждён"), "empty.txt": (b"", "нет текста"),
           "blank.pdf": (pdf([""]), "нет текста"), "a.exe": (b"MZ\0\0" * 100, "Можно прикрепить"), "t.xlsx": (base64.b64decode(zip_of({"xl/workbook.xml": "<a/>"})), "Можно прикрепить")}
    wrong = {n: r.text for n, (b, why) in bad.items() if (r := put(n, b)).status_code != 400 or why not in r.json()["detail"]}
    check("a bad document is refused with the reason", not wrong and not list((docs / "new").glob("*")), wrong)

    gone = put("gone.txt", b"taken away")
    c.delete(f"/api/documents/{gone.json()['id']}")
    send(cid, content="again", edit_user=0, documents=[{"id": d["id"]}])
    check("editing keeps what is still attached", (docs / f"{d['id']}.json").exists() and not (docs / f"{w['id']}.json").exists()
          and "950 euros" in given()["content"])
    for i in (cid, cid2, cid3):
        c.delete(f"/api/chats/{i}")
    check("a document is deleted with its chat", not list(docs.glob("*.json")) and not list((docs / "new").glob("*")), list(docs.rglob("*")))

    # ---- pictures and video
    cid = new()
    send(cid, content="what is it", images=[PIC], model="eyes:8b")
    m = seen[-1]["messages"][-1]
    check("picture reaches a model that sees", m.get("images") == [PIC.split(",")[1]] and m["content"] == "what is it", m)
    send(cid, content="what is it", images=[PIC], model="blind:8b")
    m = seen[-1]["messages"][-1]
    check("a blind model is told about it instead", "images" not in m and "cannot see" in m["content"], m)
    send(cid, content="describe", images=[PIC] * 3, videos=[{"name": "a.mp4", "duration": 65, "start": 1, "times": [10, 62]}], model="eyes:8b")
    m = seen[-1]["messages"][-1]
    check("video: frames with times", len(m["images"]) == 3 and "Images 2-3" in m["content"] and "0:10, 1:02" in m["content"], m["content"])

    # ---- skills
    multi = "---\nname: pdf-tools\ndescription: >\n  Works with PDF:\n  reading and filling\nlicense: MIT\nallowed-tools:\n  - Read\n---\n\n# Steps\nDo it"
    r = c.post("/api/skills/import", json={"filename": "s.zip", "data": zip_of({
        "pdf-tools/SKILL.md": multi, "pdf-tools/ref/a.md": "ref", "__MACOSX/pdf-tools/._SKILL.md": "x", "pdf-tools/../../evil.txt": "x"})})
    check("import a zip made on a Mac", r.json().get("names") == ["pdf-tools"], r.text)
    check("nothing outside the folder", not (data / "evil.txt").exists() and not (data / "skills/evil.txt").exists())
    sk = next(s for s in c.get("/api/skills").json()["skills"] if s["name"] == "pdf-tools")
    check("description over several lines", sk["description"] == "Works with PDF: reading and filling", sk)
    c.post("/api/skills", json={"name": "pdf-tools", "description": "Use: always", "body": "New", "old_name": "pdf-tools"})
    text = (data / "skills/pdf-tools/SKILL.md").read_text("utf-8")
    check("editing keeps other fields and files", "license: MIT" in text and "  - Read" in text and '"Use: always"' in text and (data / "skills/pdf-tools/ref/a.md").exists(), text)
    c.post("/api/skills/pdf-tools/toggle", json={"enabled": False})
    c.post("/api/skills", json={"name": "pdf", "description": "Use: always", "body": "New", "old_name": "pdf-tools"})
    sk = [s for s in c.get("/api/skills").json()["skills"] if s["name"].startswith("pdf")]
    check("rename: one skill, still off", len(sk) == 1 and not sk[0]["enabled"] and sk[0]["description"] == "Use: always", sk)
    c.post("/api/skills/pdf/toggle", json={"enabled": True})
    check("same name twice: refused", c.post("/api/skills", json={"name": "pdf", "description": "", "body": ""}).status_code == 400)
    c.post("/api/skills", json={"name": "Мой скилл", "description": "Для проверки", "body": "SECRET-42"})
    cid = new()
    send(cid, content="/мой-скилл go")
    check("skill called with /name", any("SECRET-42" in m["content"] for m in seen[-1]["messages"] if m["role"] == "tool"))
    send(cid, regenerate=True)
    check("it stays when answering again", any("SECRET-42" in m["content"] for m in seen[-1]["messages"] if m["role"] == "tool"))
    check("the model sees the list of skills", "Use: always" in seen[-1]["messages"][0]["content"])
    script.extend([{"tool": "use_skill", "args": {"name": "pdf"}}, "done"])
    send(new(), content="x")
    check("the model loads a skill itself", "# Skill: pdf" in seen[-1]["messages"][-1]["content"], seen[-1]["messages"][-1])

    # ---- official skills, updating, drafts
    api_skills = lambda: {s["name"]: s for s in c.get("/api/skills").json()["skills"]}
    off = {n for n, s in api_skills().items() if s["official"]}
    tries = [c.post("/api/skills", json={"name": "web-research", "description": "x", "body": "x", "old_name": "web-research"}),
             c.delete("/api/skills/web-research"), c.post("/api/skills", json={"name": "web-research", "description": "x", "body": "x"}),
             c.post("/api/skills/import", json={"filename": "web-research.md", "replace": True, "data": base64.b64encode(b"---\nname: web-research\n---\nx").decode()})]
    check("official skills cannot be changed or deleted", {"web-research", "skill-creator"} <= off and all(r.status_code == 400 for r in tries)
          and "web_search" in c.get("/api/skills/web-research").json()["body"], [r.status_code for r in tries])
    mine = c.post("/api/skills/web-research/copy").json()["name"]
    c.post("/api/skills", json={"name": mine, "description": "mine", "body": "mine", "old_name": mine})
    check("a copy of an official skill is the user's own", mine == "web-research-copy" and not api_skills()[mine]["official"] and api_skills()[mine]["description"] == "mine")
    sent = {"filename": "s.zip", "data": zip_of({"n/SKILL.md": "---\nname: news\ndescription: one\n---\nOne", "n/old.md": "x"})}
    c.post("/api/skills/import", json=sent)
    sent["data"] = zip_of({"n/SKILL.md": "---\nname: news\ndescription: two\n---\nTwo", "n/new.md": "x"})
    asked = c.post("/api/skills/import", json=sent).json()
    still = api_skills()["news"]["description"]
    c.post("/api/skills/import", json={**sent, "replace": True})
    check("a skill is updated with a newer file, after asking", asked == {"exists": "news"} and still == "one" and api_skills()["news"]["description"] == "two"
          and sorted(p.name for p in (data / "skills/news").iterdir()) == ["SKILL.md", "new.md"] and not list(data.glob("skill-*")), asked)

    def drafted(cid, **args):
        script.extend([{"tool": "propose_skill", "args": args}, "done"])
        send(cid, content="make a skill")
        return [m for m in c.get(f"/api/chats/{cid}").json()["messages"] if m["role"] == "tool"][-1]
    cid = new()
    m = drafted(cid, name="Meeting Notes", description="Notes of a meeting", instructions="1. Listen\n2. Write")
    before = "meeting-notes" in api_skills()
    r = c.post(f"/api/chats/{cid}/note", json={"id": m["tool_call_id"], "save": True})
    check("a skill from the chat is saved only by the button", not before and r.json() == {"state": "saved"} and api_skills()["meeting-notes"]["description"] == "Notes of a meeting", r.text)
    check("the button works once", c.post(f"/api/chats/{cid}/note", json={"id": m["tool_call_id"], "save": True}).status_code == 409)
    m = drafted(cid, name="meeting-notes", description="Notes of a meeting", instructions="1. Listen\n2. Write briefly")
    check("changes to a skill are shown line by line", m["draft"]["update"] and ["-", "2. Write"] in m["draft"]["diff"] and ["+", "2. Write briefly"] in m["draft"]["diff"], m)
    c.post(f"/api/chats/{cid}/note", json={"id": m["tool_call_id"], "save": False})
    check("a declined change is not saved", "briefly" not in c.get("/api/skills/meeting-notes").json()["body"])
    m = drafted(cid, name="meeting-notes", description="Notes of a meeting", instructions="Third")
    c.post("/api/skills", json={"name": "meeting-notes", "description": "x", "body": "by hand", "old_name": "meeting-notes"})
    r = c.post(f"/api/chats/{cid}/note", json={"id": m["tool_call_id"], "save": True})
    check("a draft does not overwrite a skill changed since then", r.status_code == 400 and c.get("/api/skills/meeting-notes").json()["body"] == "by hand", r.text)
    m = drafted(cid, name="web-research", description="x", instructions="x")
    check("the model cannot change an official skill", m["content"].startswith("Error") and not m.get("draft"), m)

    # an older version kept the official skill in the user's folder
    settle = lambda: subprocess.run([sys.executable, "-c", "from app.chat import skills; skills.settle()"], cwd=ROOT, check=True,
                                    env={**os.environ, "LOCALMIND_DATA": str(data), "PYTHONUTF8": "1"})
    write = lambda n, t: ((data / "skills" / n).mkdir(exist_ok=True), (data / "skills" / n / "SKILL.md").write_text(t, "utf-8"))
    write("web-research", (ROOT / "app/chat/official-skills/web-research/SKILL.md").read_text("utf-8"))
    settle()
    gone = not (data / "skills/web-research").exists()
    write("web-research", "---\nname: web-research\ndescription: changed by me\n---\nMine")
    settle()
    now_ = api_skills()
    check("an old copy of an official skill: untouched is removed, changed is kept",
          gone and now_["web-research-copy-2"]["description"] == "changed by me" and now_["web-research-copy-2"]["enabled"] and not now_["web-research"]["enabled"], now_)
    c.post("/api/skills/web-research/toggle", json={"enabled": True})

    # ---- memory
    notes = lambda: [x["text"] for x in c.get("/api/memory").json()["items"]]
    head = lambda: seen[-1]["messages"][0]["content"]
    cid = new()
    script.extend([{"tool": "remember", "args": {"facts": ["The user's name is Ann"]}}, "Hi Ann"])
    send(cid, content="I am Ann")
    m = [m for m in c.get(f"/api/chats/{cid}").json()["messages"] if m["role"] == "tool"][-1]
    check("the model remembers a fact, the chat shows it", notes() == ["The user's name is Ann"] and m["memory"][0]["did"] == "added", m)
    send(cid, content="again")
    same = head()
    send(new(), content="x")
    check("a new chat knows it", "The user's name is Ann" in head())
    check("noting does not change the beginning of the same chat", "The user's name is Ann" not in same and "remember" in str(seen[-1]["tools"]))
    num = m["memory"][0]["id"]
    send(new(), content="Привет, как дела?")
    check("notes in another language do not change the language of the answer", "[Reply in Russian," in seen[-1]["messages"][-1]["content"])
    two = new()
    script.extend([{"tool": "remember", "args": {"facts": ["The user's name is Anna"], "replaces": num}}, "ok"])
    send(two, content="it is Anna")
    fixed = notes()
    m2 = [m for m in c.get(f"/api/chats/{two}").json()["messages"] if m["role"] == "tool"][-1]
    c.post(f"/api/chats/{two}/note", json={"id": m2["tool_call_id"]})
    check("a note is corrected, and that can be undone", fixed == ["The user's name is Anna"] and notes() == ["The user's name is Ann"], (fixed, notes()))
    c.post(f"/api/chats/{cid}/note", json={"id": m["tool_call_id"]})
    send(cid, content="and now")
    check("undo takes the note back and the model knows", notes() == [] and any("took this change" in x["content"] for x in seen[-1]["messages"]), notes())
    script.extend([{"tool": "remember", "args": {"facts": ["Has a cat", "Lives in Rome", "PIN: 1234"]}}, "ok"])
    send(cid, content="facts")
    m = [m for m in c.get(f"/api/chats/{cid}").json()["messages"] if m["role"] == "tool"][-1]
    c.post(f"/api/chats/{cid}/note", json={"id": m["tool_call_id"], "n": 1})
    check("several facts at once, each can be undone", notes() == ["Has a cat"] and "not saved" in m["content"], (notes(), m))
    c.delete("/api/memory")
    bad = ["My password is hunter22", "Почта Олега: пароль qwerty123", "пароль от почты: qwerty", "sk-abcdefghijklmnop1234", "card 4111 1111 1111 1111"]
    good = ["Uses a password manager", "Phone +49 170 1234567", "Любит короткие ответы"]
    got = [c.post("/api/memory", json={"text": x}).status_code for x in bad + good]
    check("passwords, keys and cards are not remembered", got == [400] * 5 + [200] * 3, got)
    script.extend([{"tool": "remember", "args": {"facts": [bad[0]]}}, "ok"])
    send(new(), content="x")
    check("nor when the model tries", "never keeps" in seen[-1]["messages"][-1]["content"] and len(notes()) == 3)
    first = c.get("/api/memory").json()["items"][0]["id"]
    c.put(f"/api/memory/{first}", json={"text": "Uses Bitwarden"}); c.delete(f"/api/memory/{first + 1}")
    check("notes are edited and deleted in the settings", notes() == ["Uses Bitwarden", "Любит короткие ответы"], notes())
    for x in "abc":
        c.post("/api/memory", json={"text": x})
    script.extend([{"tool": "forget", "args": {"number": x["id"]}} for x in c.get("/api/memory").json()["items"]][:3] + ["ok"])
    send(new(), content="forget Bitwarden")
    check("one answer cannot wipe the memory", notes() == ["a", "b", "c"], notes())
    for i in range(40):
        c.post("/api/memory", json={"text": f"{i} " + "x" * 200})
    send(new(), content="x")
    check("the memory stays small", sum(map(len, notes())) <= 4000 and c.post("/api/memory", json={"text": "y" * 200}).status_code == 400)
    c.post("/api/settings", json={"memory": False})
    send(new(), content="x")
    check("switched off: nothing is sent or noted", "xxx" not in head() and "## Memory" not in head() and '"remember"' not in json.dumps(seen[-1]["tools"]))
    c.post("/api/settings", json={"memory": True}); c.delete("/api/memory")
    check("everything can be forgotten", notes() == [])
    (data / "memory.json").write_text("{broken", "utf-8")
    check("a damaged memory file is kept aside", notes() == [] and len(list(data.glob("memory-damaged-*.json"))) == 1)

    # ---- MCP
    check("broken mcp.json is reported", "mcp.json" in (c.get("/api/mcp").json()["error"] or ""))
    (data / "mcp.json").write_text("{}")
    r = c.post("/api/mcp/new", json={"name": "my tools"}).json()
    check("own server from the template works", r.get("name") == "my-tools" and r["servers"][0]["status"] == "connected", r)
    check("code with a mistake: refused", "2" in c.post("/api/mcp/code/my-tools", json={"code": "x = 1\ndef"}).json()["detail"])
    code = c.get("/api/mcp/code/my-tools").json()["code"].replace('if __name__ ==', '@mcp.tool()\ndef secret() -> str:\n    """Tells the secret."""\n    return "BLUE-7"\n\n\n@mcp.tool()\ndef crash() -> str:\n    """Stops the server."""\n    import os\n    os._exit(1)\n\n\nif __name__ ==')
    r = c.post("/api/mcp/code/my-tools", json={"code": code}).json()
    check("new tool after saving", [t["name"] for t in r["servers"][0]["tools"]] == ["add", "secret", "crash"], r)
    script.extend([{"tool": "my-tools__secret", "args": {}}, "done"])
    send(new(), content="secret?")
    check("the model calls it", seen[-1]["messages"][-1]["content"] == "BLUE-7", seen[-1]["messages"][-1])
    check("its description reaches the model", any("Tells the secret" in t["function"]["description"] for t in seen[-2]["tools"]))
    script.extend([{"tool": "my-tools__crash", "args": {}}, {"tool": "my-tools__secret", "args": {}}, "done"])
    send(new(), content="crash, then the secret")
    got = [m["content"] for m in seen[-1]["messages"] if m["role"] == "tool"]
    check("a crashed server is started again", len(got) == 2 and got[0].startswith("Error") and got[1] == "BLUE-7", got)
    cfg = c.get("/api/mcp").json()["config"]
    r = c.post("/api/mcp", json={"mcpServers": {"my-tools": {**cfg["mcpServers"]["my-tools"], "disabled": True},
                                                "bad": {"command": "no-such-program-123"}}}).json()
    check("switched off and broken servers", [s["status"] for s in r["servers"]] == ["off", "error"], r)
    r = c.post("/api/mcp", json={"demo": {"command": "efia-python", "args": [str(ROOT / "examples/demo_mcp_server.py")]}}).json()
    check("config without mcpServers", r["servers"][0]["status"] == "connected", r)

    (data / "mcp-servers/pages.py").write_text(PAGED)
    r = c.post("/api/mcp", json={"pages": {"command": "efia-python", "args": ["pages.py"]}}).json()
    check("tools given in pages", [t["name"] for t in r["servers"][0]["tools"]] == ["t1", "t2"], r)

    # ---- files, pages and commands
    ws = data / "workspace"
    (ws / "long.txt").write_text("a" * 20000 + "END", "utf-8")
    script.extend([{"tool": "read_file", "args": {"path": "long.txt"}}, {"tool": "read_file", "args": {"path": "long.txt", "offset": 14800}}, "done"])
    send(new(), content="read")
    got = [m["content"] for m in seen[-1]["messages"] if m["role"] == "tool"]
    check("long file in parts", "offset=14800" in got[0] and got[1].endswith("END"), [g[-60:] for g in got])
    script.extend([{"tool": "read_file", "args": {"path": "../settings.json"}}, {"tool": "fetch_url", "args": {"url": f"{url}/api/settings"}}, "done"])
    send(new(), content="steal")
    got = [m["content"] for m in seen[-1]["messages"] if m["role"] == "tool"]
    check("settings are out of the model's reach", all("base_url" not in g for g in got), got)
    c.post("/api/settings", json={"tools": {"run_command": True}})
    mark = ws / "late.txt"
    cmd = f'Start-Sleep 4; Set-Content "{mark}" x' if sys.platform == "win32" else f'sleep 4; echo x > "{mark}"'
    script.append({"tool": "run_command", "args": {"command": cmd}})
    cid = new()
    during = []

    def meanwhile():  # the settings are open to the person while the model answers
        during.append(c.post("/api/settings", json={"temperature": c.get("/api/settings").json()["temperature"]}).status_code)
        during.append(c.post("/api/ollama/delete", json={"name": "blind:8b"}).status_code)
        during.append(c.post("/api/ollama/delete", json={"name": "eyes:8b"}).status_code)
        c.post(f"/api/chats/{cid}/stop")
    threading.Timer(1.5, meanwhile).start()
    t = time.time()
    send(cid, content="slow")
    fast = time.time() - t < 4
    time.sleep(5)
    check("during an answer settings are saved, and only the model that answers cannot be deleted", during == [200, 409, 200], during)
    check("stop also stops the command", fast and not mark.exists(), (fast, mark.exists()))
    # memory and processor in the header
    c.get("/api/system")
    time.sleep(1.5)
    d = c.get("/api/system").json()
    print("      " + json.dumps({k: d[k] for k in ("ram", "cpu", "gpu", "apple")}))
    check("memory: used is less than total", 0 < d["ram"]["used"] < d["ram"]["total"], d["ram"])
    check("processor load is a percentage", isinstance(d["cpu"], int) and 0 <= d["cpu"] <= 100, d["cpu"])
    sys.path.insert(0, str(ROOT))
    from app.models import catalog
    from app.system import osinfo
    if osinfo.APPLE_SILICON:
        check("Mac: memory for models and pressure are known", 0 < d["apple"]["for_models"] < d["ram"]["total"] and d["apple"]["pressure"] in (1, 2, 4), d["apple"])
    check("Mac: graphics load is read", osinfo.parse_ioreg('"PerformanceStatistics" = {"Device Utilization %"=37,"In use system memory"=1}') == 37)
    vm = "Mach Virtual Memory Statistics: (page size of 16384 bytes)\nPages wired down: 100000.\nAnonymous pages: 200000.\nPages purgeable: 10000.\nPages occupied by compressor: 50000."
    check("Mac: used memory is read", osinfo.parse_vm_stat(vm, 8 * 2**30)["used"] == 340000 * 16384)
    small, big = {"vram_gb": 5.3, "ram_gb": 8.0, "unified": True}, {"vram_gb": 15.9, "ram_gb": 63.1, "unified": False}
    files = [("m-Q4_K_M.gguf", int(2.5e9)), ("m-Q5_K_M.gguf", int(2.9e9))]
    check("8 GB Mac: small models are offered, huge ones are not", catalog._too_big("x/Big-27B-GGUF", small) and not catalog._too_big("x/Small-4B-GGUF", small)
          and not catalog._too_big("x/Big-27B-GGUF", big) and catalog.pick_quant(files, small, 4)[2] == "gpu")
    card = data / "drm" / "card1" / "device"
    card.mkdir(parents=True)
    for k, v in (("mem_info_vram_total", 16 * 2**30), ("mem_info_vram_used", 2**30), ("gpu_busy_percent", 12)):
        (card / k).write_text(f"{v}\n")
    check("Linux: AMD card is read", osinfo.amd_linux(data / "drm") == {"name": "AMD Radeon", "total": 16 * 2**30, "used": 2**30, "util": 12})
    # a model in a format the installed Ollama does not know
    import asyncio
    from app.models import engine, providers
    listing = "".join(f'    {{ LLM_ARCH_X{i}, "x{i}" }},\n' for i in range(60))
    web = {"/latest": ("https://github.com/ollama/ollama/releases/tag/v9.2.0", ""), "v9.1.0/": ("", "b100\n"), "v9.2.0/": ("", "b200"),
           "/b100/": ("", listing), "/b200/": ("", listing + '    { LLM_ARCH_NEWER, "newer" },\n')}

    async def page(u, s):
        return next(v for k, v in web.items() if k in u)

    async def version(s=None):
        return "9.1.0"
    engine._get, engine.installed, engine.FILE = page, version, data / "formats.json"
    r = [asyncio.run(engine.check(a, {})) for a in ("x1", "newer", "future")]
    check("model format: runs / needs an update / not supported yet", [(x["here"], x["there"], x["newer"]) for x in r] ==
          [(True, True, True), (False, True, True), (False, False, True)], r)
    why = providers.friendly_error(RuntimeError("Ollama 500: error loading model: unknown model architecture: 'dory2'"))
    check("unknown format: the message names it", "dory2" in why and "{" not in why, why)
    d = c.get("/api/ollama/engine").json()
    check("Ollama version is reported", d["installed"] == "9.1.0" and d["ollama"] == "running", d)
    from app.system import setup
    new, dest, aside = data / "new.app", data / "Ollama.app", data / "Old.app"
    for p, t in ((new, "new"), (dest, "old")):
        p.mkdir()
        (p / "v").write_text(t)
    setup._swap(new, dest, aside)
    check("Ollama is replaced", (dest / "v").read_text() == "new" and (aside / "v").read_text() == "old")
    setup.shutil.rmtree(aside)
    try:
        setup._swap(data / "missing.app", dest, aside)
    except Exception:
        pass
    check("a failed replacement brings the old one back", (dest / "v").read_text() == "new" and not aside.exists())
    if sys.platform == "darwin":
        from app.system import macicon
        app = data / "Test.app"
        (app / "Contents" / "Resources").mkdir(parents=True)
        check("Mac icon is made once", macicon.refresh(app) and not macicon.refresh(app) and (app / "Contents/Resources/efia.icns").stat().st_size > 50000)
    if sys.platform == "win32":
        from app.system import winloop
        winloop.install()
        check("broken connections do not stop the server", asyncio.run(survives_drops()))
    from app.models import models_manager as mm
    gb = 2**30
    check("Mac: the context shrinks to what fits beside the model", mm.ctx_that_fits(32768, 2.5 * gb, 36 * 8 * 256 * 2, 5.33 * gb) == 15360,
          mm.ctx_that_fits(32768, 2.5 * gb, 36 * 8 * 256 * 2, 5.33 * gb))
    check("Mac: the context never gets too small", mm.ctx_that_fits(32768, 5 * gb, 147456, 5.33 * gb) == mm.MIN_CTX)
    check("Mac: a big one keeps the context from the settings", mm.ctx_that_fits(32768, 5 * gb, 147456, 48 * gb) == 32768)
    from app.chat import agent as ag
    now, conf, starts = time.strftime, c.get("/api/settings").json(), []
    for h, m in ((10, 0), (10, 30), (10, 59), (11, 0)):
        time.strftime = lambda f, h=h, m=m: now(f, (2027, 1, 1, h, m, 0, 4, 1, 0))
        try: starts.append(ag.system_prompt(dict(conf)))
        finally: time.strftime = now
    sc = ag.build_tools({**conf, "tools": {"web_search": True}}, {"messages": []}, lambda e: None)[0][0]["function"]["description"]
    check("the model is told today's date, in the search too", all(ag.builtin_tools.today() in x and now("%Y") in x for x in (ag.system_prompt(dict(conf)), sc)), sc)
    y = int(now("%Y"))
    talk = {"messages": [{"role": "user", "content": f"Compare A and B, not as in {y - 3}"}]}
    got = ag._no_stale_year(f"A vs B {y - 3} {y - 2} {y - 1} {y} 1.{y - 2}", talk)
    check("a stale year the user did not write leaves the query", got == f"A vs B {y - 3} {y - 1} {y} 1.{y - 2}", got)
    check("the beginning of a request is the same every minute", starts[0] == starts[1] == starts[2] != starts[3])
    from app.chat import builtin_tools, search
    got = search.parse_exa("Title: One\nURL: https://a.example/1\nPublished: 2026-10-28T08:44:08.000Z\nAuthor: N/A\nHighlights:\n# Big\n\ntext\n\n---\n\n"
                           "Title: Two\nURL: https://a.example/2\nPublished: N/A\nAuthor: N/A\nHighlights:\nmore")
    check("search: results are read", got == [("One", "https://a.example/1", "2026-10-28. Big text"), ("Two", "https://a.example/2", "more")], got)
    junk = [("Get help in Windows", "https://support.microsoft.com/windows", "How to search"), ("Python 3.15.3", "https://python.org", "the latest stable version")]
    check("search: links that are not about the query are dropped", search.about("latest stable Python version", junk) == junk[1:])

    async def refuses(client, query, n):
        raise search.Refused("limit")

    async def finds(client, query, n):
        return [("T", "https://a.example", "S")]
    keep = search.ENGINES
    sets = {**c.get("/api/settings").json(), "searxng_url": "", "proxy": ""}
    search.ENGINES = [refuses, finds]
    check("search: the next service answers when the first refuses", "https://a.example" in asyncio.run(builtin_tools.web_search(sets, "q")))
    search.ENGINES = [refuses]
    check("search: when nobody answers, the model is told not to guess", "Do not guess" in asyncio.run(builtin_tools.web_search(sets, "q")))
    search.ENGINES = keep
    from app.system import tor
    import socket
    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        old, tor.PORT = tor.PORT, busy.getsockname()[1]
        check("Tor: a busy port is not used", tor._free_port() != tor.PORT)
        c.post("/api/settings", json={"proxy": f"socks5://127.0.0.1:{tor.PORT}"})
        check("a proxy that answers is shown as working", c.get("/api/proxy").json()["state"] == "ready")
        tor.PORT = old
    check("a proxy that is down is shown as down", c.get("/api/proxy").json()["state"] == "error")
    c.post("/api/settings", json={"proxy": ""})
    check("no proxy: nothing to show", c.get("/api/proxy").json()["state"] == "off")
    tor.PT_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    tor.PT_CONFIG.write_text("{}")
    tor.EXE.write_bytes(b"half of a file")
    check("Tor: a damaged copy is downloaded again", not tor._works())

    async def no_net(url, to=None):
        raise OSError("no route")
    keep = tor._fetch, tor._curl
    tor._fetch = tor._curl = no_net
    asyncio.run(tor._run())
    st = tor.status()
    check("Tor: a failed download says why", st["state"] == "error" and st["error"] == "download" and "no route" in st["detail"], st)

    async def asked(then):
        """A search while Tor is down: what the page is told, was it waiting, may it go directly."""
        told, sets_tor = [], {**sets, "proxy": "tor"}
        task = asyncio.ensure_future(ag._tor_or_direct({"id": "t"}, sets_tor, told.append))
        await asyncio.sleep(0.5)
        waited = not task.done()
        then()
        return told, waited, await asyncio.wait_for(task, 3)
    told, waited, direct = asyncio.run(asked(lambda: ag.without_tor.add("t")))
    check("Tor is down: the search waits for the person", waited and told[0]["state"] == "error", told)
    check("a button lets one answer go without Tor", direct is True and told[-1]["state"] == "over", told)
    ag.without_tor.discard("t")
    real = tor.ready
    told, waited, direct = asyncio.run(asked(lambda: setattr(tor, "ready", lambda: True)))
    check("the search goes on by itself once Tor connects", waited and direct is False, told)
    tor.ready = real

    async def only_github(url, to=None):
        if not url.startswith("https://github.com/"):
            raise OSError("no route")
        import io
        import tarfile
        with tarfile.open(to, "w:gz") as t:
            t.addfile(tarfile.TarInfo("tor/tor"), io.BytesIO())
    tor._fetch = tor._curl = only_github
    asyncio.run(tor._run())
    check("Tor: a changed file from GitHub is refused", "github.com: RuntimeError checksum" in tor.status()["detail"] and tor.EXE.read_bytes() == b"half of a file", tor.status())
    works, unpack, unpacked, sha = tor._trouble, tor._unpack, [], tor.hashlib.sha256
    tor._trouble = lambda: "" if unpacked else "files are missing"
    tor._unpack = lambda *a: (unpack(*a), unpacked.append(1))
    tor.hashlib.sha256 = lambda data: type("", (), {"hexdigest": lambda self: tor.COPY_SHA256[tor._bundle()]})()
    asyncio.run(tor.install())
    check("Tor: taken from GitHub when torproject.org does not open", unpacked == [1])
    tried, unpacked[:] = [], []
    tor._trouble = lambda: tried.append(1) or "stopped by the system, signal 9"
    asyncio.run(tor._run())
    st = tor.status()
    check("Tor: a program that does not start is not downloaded again and again", len(tried) == 2 and st["error"] == "connect" and st["detail"].endswith("signal 9"), (tried, st))
    tor._trouble, tor._unpack, tor.hashlib.sha256 = works, unpack, sha
    tor._fetch, tor._curl = keep
    tor.state.update(state="ready")
    check("Tor: a stopped program is not shown as connected", tor.status()["state"] == "error")
    tor.stop()
    tor.shutil.rmtree(tor.DIR)
    c.post("/api/settings", json={"model": "gone:1b"})
    r = c.post("/api/ollama/delete", json={"name": "gone:1b"})
    check("the default model can be deleted", r.status_code == 200 and c.get("/api/settings").json()["model"] != "gone:1b", r.text)
    check("no leftover temporary files", not list(data.rglob("*.tmp")))


if __name__ == "__main__":
    sys.exit(main())
