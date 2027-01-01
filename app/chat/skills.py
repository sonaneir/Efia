"""Skills, in the same format as Claude skills: a folder with SKILL.md
(frontmatter: name, description) plus any extra files it refers to.

The model sees names + descriptions in the system prompt and loads the full
instructions with the use_skill tool. The user can also call a skill directly
with /name in the composer; then the server loads it before the model starts.
"""
import base64
import io
import json
import re
import shutil
import zipfile
from pathlib import Path

from ..config import SKILLS, load_settings, save_settings, write_text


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
    for d in sorted(SKILLS.iterdir()):
        f = d / "SKILL.md"
        if d.is_dir() and f.exists():
            meta, body = _parse(f.read_text("utf-8", errors="replace"))
            out.append({"name": meta.get("name") or d.name, "description": meta.get("description", ""),
                        "dir": str(d), "folder": d.name,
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
    return {"name": sk["name"], "description": meta.get("description", ""), "body": body.strip(), "folder": sk["folder"]}


def _slug(name):
    s = re.sub(r"[^\w.-]+", "-", name.strip().lower()).strip("-.")
    if not s:
        raise ValueError("Нужно имя скилла")
    return s


def save(name, description, body, old_name=None):
    """A new skill, or changes to old_name: its other files and frontmatter fields stay as they are."""
    description = " ".join(description.split())
    old = _find(old_name) if old_name else None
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
    sk = _find(name)
    if sk:
        shutil.rmtree(sk["dir"])


def import_file(filename, data_b64):
    """Import a Claude-style skill: a .zip with a folder containing SKILL.md, or a bare SKILL.md."""
    data = base64.b64decode(data_b64.split(",", 1)[-1])
    if filename.lower().endswith(".md"):
        meta, body = _parse(data.decode("utf-8", errors="replace"))
        name = meta.get("name") or Path(filename).stem
        return [save(name if name.upper() != "SKILL" else "my-skill", meta.get("description", ""), body)]
    zf = zipfile.ZipFile(io.BytesIO(data))
    # archives made on a Mac also hold "__MACOSX/…/._SKILL.md": not a skill
    names = [n for n in zf.namelist() if not n.startswith("__MACOSX/") and not n.endswith((".DS_Store", "/"))]
    roots = sorted({n[:-len("SKILL.md")] for n in names if n.split("/")[-1] == "SKILL.md"})
    if not roots:
        raise ValueError("В архиве нет SKILL.md")
    made = []
    for root in roots:
        meta, _ = _parse(zf.read(root + "SKILL.md").decode("utf-8", errors="replace"))
        name = _slug(meta.get("name") or root.strip("/").split("/")[-1] or Path(filename).stem)
        dest = (SKILLS / name).resolve()
        if dest.exists() or _find(meta.get("name") or name):
            raise ValueError(f"Скилл «{name}» уже есть — удалите старый или переименуйте")
        for n in names:
            if not n.startswith(root):
                continue
            out = (dest / n[len(root):]).resolve()
            if not out.is_relative_to(dest):  # zip-slip guard
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(zf.read(n))
        made.append(name)
    return made


SCHEMA = {"type": "function", "function": {
    "name": "use_skill",
    "description": "Load the full instructions of a skill by name. Call it BEFORE answering when the task matches "
                   "the description of a skill, then follow the instructions strictly.",
    "parameters": {"type": "object", "properties": {"name": {"type": "string", "description": "Name of the skill from the list"}},
                   "required": ["name"]}}}
