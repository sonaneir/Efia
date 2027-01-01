"""Skills, in the same format as Claude skills: a folder with SKILL.md
(frontmatter: name, description) plus any extra files it refers to.

The model sees names + descriptions in the system prompt and loads the full
instructions with the use_skill tool. The user can also call a skill directly
with /name in the composer; then the server loads it before the model starts.
"""
import base64
import difflib
import hashlib
import io
import json
import re
import shutil
import uuid
import zipfile
from pathlib import Path

from ..config import SKILLS, load_settings, save_settings, write_text

# skills that come with Efia: read-only, updated together with it
OFFICIAL = Path(__file__).resolve().parent / "official-skills"
# texts of web-research from the time when it lay in the user's folder: an untouched copy is not the user's own skill
_OLD_OFFICIAL = {"b1910d2570229b1a9d7ae55a3cff710e59ceabe81232b59a9637bdecd722a8c8",
                 "8bfdef1b9d061dd68dde6718cbbf25b5047a31b255f48a2947d8efd63151938a"}


class Exists(ValueError):
    """The user has these skills already: the page asks whether to replace them."""


_FRONT = re.compile(r"^\ufeff?---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)(.*)$", re.S)


def _fields(front):
    """Top-level keys of the frontmatter as [(key, raw text with the lines that belong to it)]."""
    out = []
    for line in front.split("\n"):
        m = re.match(r"([A-Za-z][\w-]*):(.*)$", line)
        if m:
            out.append([m.group(1), m.group(2).strip()])
        elif out:
            out[-1][1] += "\n" + line
    return out


def _value(raw):
    """The small part of YAML that skills use: plain and quoted text, text over several lines, > and | blocks."""
    first, *rest = raw.split("\n")
    rest = [x.strip() for x in rest]
    if re.fullmatch(r"[>|][+-]?\d*", first):
        return ("\n" if first[0] == "|" else " ").join(rest).strip()
    v = " ".join([first] + [x for x in rest if x]).strip()
    if len(v) > 1 and v[0] == v[-1] == '"':
        try:
            return json.loads(v)
        except ValueError:
            return v[1:-1]
    if len(v) > 1 and v[0] == v[-1] == "'":
        return v[1:-1].replace("''", "'")
    return v


def _parse(text):
    m = _FRONT.match(text.replace("\r\n", "\n"))
    if not m:
        return {}, text
    return {k: _value(raw) for k, raw in _fields(m.group(1))}, m.group(2)


def _quote(v):
    """Quoted only when YAML would read the plain text differently, so that Claude can read the file too."""
    plain = v and not re.search(r": |\s#|:$", v) and v[0] not in "\"'[]{}>|*&!%#`@,?-" and not v.isdigit()
    return v if plain else json.dumps(v, ensure_ascii=False)


def _all():
    out = []
    for d in [*sorted(OFFICIAL.iterdir()), *sorted(SKILLS.iterdir())]:
        f = d / "SKILL.md"
        if d.is_dir() and f.exists():
            meta, body = _parse(f.read_text("utf-8", errors="replace"))
            out.append({"name": meta.get("name") or d.name, "description": meta.get("description", ""),
                        "dir": str(d), "folder": d.name, "official": d.parent == OFFICIAL,
                        "files": sum(1 for p in d.rglob("*") if p.is_file()) - 1})
    return out


def list_skills(include_disabled=False):
    off = set(load_settings().get("disabled_skills", []))
    out = []
    for sk in _all():
        sk["enabled"] = sk["name"] not in off
        if include_disabled or sk["enabled"]:
            out.append(sk)
    return out


def _find(name):
    return next((s for s in _all() if s["name"] == name), None)


def _own(name):
    """The user's skill, or a refusal: the ones that come with Efia stay as they are."""
    sk = _find(name)
    if sk and sk["official"]:
        raise ValueError(f"«{name}» — официальный скилл, его нельзя изменить. Сделайте копию")
    return sk


def _free(name):
    """name, or name-2, name-3…"""
    n, i = name, 2
    while _find(n) or (SKILLS / n).exists():
        n, i = f"{name}-{i}", i + 1
    return n


def _rename(folder, name):
    """Moves a folder to a new name and writes that name into SKILL.md, leaving everything else as it is."""
    f = folder / "SKILL.md"
    m = _FRONT.match(f.read_text("utf-8", errors="replace").replace("\r\n", "\n"))
    front = [f"{k}: {raw}" for k, raw in _fields(m.group(1)) if k != "name"] if m else ["description: "]
    body = m.group(2) if m else f.read_text("utf-8", errors="replace")
    write_text(f, "---\n" + "\n".join([f"name: {_quote(name)}"] + front) + "\n---\n" + body)
    if folder.name != name:
        folder.rename(SKILLS / name)


def settle():
    """At start: a skill of the user must not hide behind an official one with the same name."""
    official = {s["name"] for s in _all() if s["official"]}
    for sk in _all():
        if sk["official"] or sk["name"] not in official:
            continue
        folder = Path(sk["dir"])
        try:
            text = (folder / "SKILL.md").read_bytes().replace(b"\r\n", b"\n").strip()
            if sk["files"] == 0 and hashlib.sha256(text).hexdigest() in _OLD_OFFICIAL:
                shutil.rmtree(folder)
                continue
            off = load_settings().get("disabled_skills", [])
            name = _free(sk["name"] + "-copy")
            _rename(folder, name)
            # the user has changed it: theirs goes on working, or stays off, and the official one waits switched off
            save_settings({"disabled_skills": sorted({*off, sk["name"], *([name] if sk["name"] in off else [])})})
        except OSError as e:
            print("skills:", e)


def get_skill(name):
    sk = next((s for s in list_skills() if s["name"] == name), None)
    if not sk:
        return f"Skill '{name}' not found. Available: {', '.join(s['name'] for s in list_skills()) or 'none'}"
    d = Path(sk["dir"])
    _, body = _parse((d / "SKILL.md").read_text("utf-8", errors="replace"))
    extra = [str(p) for p in d.rglob("*") if p.is_file() and p.name != "SKILL.md"]
    files = ("\n\nFiles of the skill (read them with read_file when the instructions refer to them):\n" + "\n".join(extra)) if extra else ""
    return f"# Skill: {name}\nFolder: {d}\n\n{body.strip()}{files}"


def mentioned(text):
    """Skills the user named in the message: '/name' or 'скилл name'."""
    names = {s["name"] for s in list_skills()}
    found = []
    for m in re.finditer(r"(?:^|\s)/([\w.-]+)|скилл[ауеом]*\s+[«\"']?([\w.-]+)", text or "", re.I):
        n = m.group(1) or m.group(2)
        if n in names and n not in found:
            found.append(n)
    return found


def raw(name):
    sk = _find(name)
    if not sk:
        return None
    meta, body = _parse((Path(sk["dir"]) / "SKILL.md").read_text("utf-8", errors="replace"))
    return {"name": sk["name"], "description": meta.get("description", ""), "body": body.strip(), "folder": sk["folder"], "official": sk["official"]}


def _slug(name):
    s = re.sub(r"[^\w.-]+", "-", name.strip().lower()).strip("-.")
    if not s:
        raise ValueError("Нужно имя скилла")
    return s


def save(name, description, body, old_name=None):
    """A new skill, or changes to old_name: its other files and frontmatter fields stay as they are."""
    description = " ".join(description.split())
    old = _own(old_name) if old_name else None
    name = old_name if old and name.strip() == old_name else _slug(name)
    target, front = SKILLS / name, []
    if not old or name != old_name:
        if target.exists() or _find(name):
            raise ValueError(f"Скилл «{name}» уже есть")
    if old:
        folder = Path(old["dir"])
        m = _FRONT.match((folder / "SKILL.md").read_text("utf-8", errors="replace").replace("\r\n", "\n"))
        front = [(k, raw) for k, raw in _fields(m.group(1)) if k not in ("name", "description")] if m else []
        if name != old_name:
            folder.rename(target)
            off = load_settings().get("disabled_skills", [])
            if old_name in off:
                save_settings({"disabled_skills": [name if x == old_name else x for x in off]})
        else:
            target = folder
    target.mkdir(parents=True, exist_ok=True)
    lines = [f"name: {_quote(name)}", f"description: {_quote(description)}"] + [f"{k}: {raw}" for k, raw in front]
    write_text(target / "SKILL.md", "---\n" + "\n".join(lines) + f"\n---\n\n{body.strip()}\n")
    return name


def delete(name):
    sk = _own(name)
    if sk:
        shutil.rmtree(sk["dir"])


def copy(name):
    """The user's own copy of any skill. Returns its name."""
    sk = _find(name)
    if not sk:
        raise ValueError("Скилл не найден")
    new = _free(name + "-copy")
    shutil.copytree(sk["dir"], SKILLS / new)
    _rename(SKILLS / new, new)
    return new


def _put(dest, files):
    """Writes a skill folder whole; the old one comes back if something goes wrong."""
    new, old = SKILLS.parent / f"skill-new-{uuid.uuid4().hex[:8]}", SKILLS.parent / f"skill-old-{uuid.uuid4().hex[:8]}"
    try:
        for rel, data in files:
            out = (new / rel).resolve()
            if not out.is_relative_to(new.resolve()):  # zip-slip guard
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
        if dest.exists():
            dest.rename(old)
        try:
            new.rename(dest)
        except OSError:
            if old.exists():
                old.rename(dest)
            raise
    finally:
        shutil.rmtree(new, ignore_errors=True)
        shutil.rmtree(old, ignore_errors=True)


def import_file(filename, data_b64, replace=False):
    """Import a Claude-style skill: a .zip with a folder containing SKILL.md, or a bare SKILL.md.
    A skill the user already has is updated only with replace."""
    data = base64.b64decode(data_b64.split(",", 1)[-1])
    if filename.lower().endswith(".md"):
        meta, body = _parse(data.decode("utf-8", errors="replace"))
        name = meta.get("name") or Path(filename).stem
        name = name if name.upper() != "SKILL" else "my-skill"
        old = _own(name) or _own(_slug(name))
        if old and not replace:
            raise Exists(old["name"])
        return [save(old["name"] if old else name, meta.get("description", ""), body, old["name"] if old else None)]
    zf = zipfile.ZipFile(io.BytesIO(data))
    # archives made on a Mac also hold "__MACOSX/…/._SKILL.md": not a skill
    names = [n for n in zf.namelist() if not n.startswith("__MACOSX/") and not n.endswith((".DS_Store", "/"))]
    roots = sorted({n[:-len("SKILL.md")] for n in names if n.split("/")[-1] == "SKILL.md"})
    if not roots:
        raise ValueError("В архиве нет SKILL.md")
    made, known = [], []
    for root in roots:
        meta, _ = _parse(zf.read(root + "SKILL.md").decode("utf-8", errors="replace"))
        name = _slug(meta.get("name") or root.strip("/").split("/")[-1] or Path(filename).stem)
        old = _own(meta.get("name") or name) or _own(name)
        dest = Path(old["dir"]) if old else SKILLS / name
        if old or dest.exists():
            known.append(old["name"] if old else name)
        made.append((root, dest, meta.get("name") or name))
    if known and not replace:  # nothing is written before the person agrees
        raise Exists(", ".join(known))
    for root, dest, _ in made:
        _put(dest, [(n[len(root):], zf.read(n)) for n in names if n.startswith(root)])
    return [name for *_, name in made]


# ------------------------------------------------------------------ drafts made by the model
def _text(description, body):
    return [description, ""] + body.strip().split("\n")


async def propose(name, description, instructions):
    """Shows a new or changed skill in the chat. Nothing is saved before the person presses the button."""
    try:
        _slug(name)
    except ValueError:
        return "Error: a skill needs a name."
    try:
        old = _own(name) or _own(_slug(name))
    except ValueError:
        return f"Error: '{name}' is a built-in skill and cannot be changed. Propose it under a new name, such as '{_free(_slug(name) + '-copy')}'."
    description, body = " ".join(str(description).split()), str(instructions).strip()
    if not body or not description:
        return "Error: a skill needs a description and instructions."
    was = raw(old["name"]) if old else None
    if was and (was["description"], was["body"]) == (description, body):
        return "Error: nothing has changed compared with the saved skill."
    diff = [[x[0], x[2:]] for x in difflib.ndiff(_text(was["description"], was["body"]) if was else [], _text(description, body)) if x[0] != "?"]
    return {"text": "The draft is shown to the user with a Save button. It is not saved yet. Do not repeat its text, say briefly what it does or what has changed.",
            "draft": {"name": old["name"] if old else _slug(name), "description": description, "body": body, "update": bool(old),
                      "was": hashlib.sha256((was["description"] + "\n" + was["body"]).encode()).hexdigest() if was else "", "diff": diff}}


def accept(draft):
    """The person pressed Save under a draft."""
    now = raw(draft["name"])
    if (hashlib.sha256((now["description"] + "\n" + now["body"]).encode()).hexdigest() if now else "") != draft["was"]:
        raise ValueError("Скилл с тех пор изменился. Попросите модель предложить правку заново")
    return save(draft["name"], draft["description"], draft["body"], draft["name"] if now else None)


SCHEMA = {"type": "function", "function": {
    "name": "use_skill",
    "description": "Load the full instructions of a skill by name. Call it BEFORE answering when the task matches "
                   "the description of a skill, then follow the instructions strictly.",
    "parameters": {"type": "object", "properties": {"name": {"type": "string", "description": "Name of the skill from the list"}},
                   "required": ["name"]}}}


PROPOSE = {"type": "function", "function": {
    "name": "propose_skill",
    "description": "Show the user a draft of a new skill, or of changes to one of their skills, with a Save button. "
                   "Load the skill-creator skill first.",
    "parameters": {"type": "object", "properties": {
        "name": {"type": "string", "description": "lowercase words with hyphens; the existing name to change a skill"},
        "description": {"type": "string", "description": "one sentence: what it does and when to use it"},
        "instructions": {"type": "string", "description": "the whole text of the skill in Markdown"}},
        "required": ["name", "description", "instructions"]}}}
