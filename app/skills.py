"""Skills, in the same format as Claude skills: a folder with SKILL.md
(frontmatter: name, description) plus any extra files it refers to.

The model sees names + descriptions in the system prompt and loads the full
instructions with the use_skill tool. The user can also call a skill directly
with /name in the composer; then the server loads it before the model starts.
"""
import base64
import io
import re
import shutil
import zipfile
from pathlib import Path

from .config import SKILLS, load_settings


def _parse(text):
    meta, body = {}, text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line and not line.startswith((" ", "\t")):
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"').strip("'")
        body = m.group(2)
    return meta, body


def _all():
    out = []
    for d in sorted(SKILLS.iterdir()):
        f = d / "SKILL.md"
        if d.is_dir() and f.exists():
            meta, body = _parse(f.read_text("utf-8", errors="replace"))
            out.append({"name": meta.get("name", d.name), "description": meta.get("description", ""),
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
    name = _slug(name)
    if "\n" in description:
        description = " ".join(description.split())
    target = SKILLS / name
    if old_name and old_name != name:
        old = _find(old_name)
        if old and not target.exists():
            Path(old["dir"]).rename(target)
    elif not old_name and target.exists():
        raise ValueError(f"Скилл «{name}» уже есть")
    target.mkdir(parents=True, exist_ok=True)
    (target / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description.strip()}\n---\n\n{body.strip()}\n", "utf-8")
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
        return [save(name, meta.get("description", ""), body)]
    zf = zipfile.ZipFile(io.BytesIO(data))
    roots = sorted({n.rsplit("SKILL.md", 1)[0] for n in zf.namelist() if n.endswith("SKILL.md")})
    if not roots:
        raise ValueError("В архиве нет SKILL.md")
    made = []
    for root in roots:
        meta, _ = _parse(zf.read(root + "SKILL.md").decode("utf-8", errors="replace"))
        name = _slug(meta.get("name") or root.strip("/").split("/")[-1] or Path(filename).stem)
        dest = (SKILLS / name).resolve()
        if dest.exists():
            raise ValueError(f"Скилл «{name}» уже есть — удалите старый или переименуйте")
        for n in zf.namelist():
            if not n.startswith(root) or n.endswith("/"):
                continue
            out = (dest / n[len(root):]).resolve()
            if not str(out).startswith(str(dest)):  # zip-slip guard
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
