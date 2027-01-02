"""Opens a pull request as a separate test copy of Efia, to look at it before merging.

    .venv/Scripts/python tests/try_pr.py 30           (Windows)
    .venv/bin/python tests/try_pr.py 30               (macOS, Linux)
    ... tests/try_pr.py 30 --server                   no window, prints the address
    ... tests/try_pr.py 30 --commit=1a2b3c4d5         only if this is still its last commit: the one you have read
    ... tests/try_pr.py 30 --clean                    deletes the test copy
    ... tests/try_pr.py my-branch                     the same for a branch of this repository

It takes main with the pull request already merged into it: exactly what people would get. The copy has its own folder,
chats and settings; your Efia can stay open. Models are shared, because Ollama is one for the computer.

READ THE CODE FIRST. This runs it with all your rights: a separate folder is not protection from a harmful program.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# these run before anything is shown, or decide what gets installed and checked
CAREFUL = re.compile(r"^(\.github/|\.claude/|install|main\.py|run\.|requirements\.txt|app/update\.py|app/system/|tests/|VERSION)|\.(pyc|pth|exe|dll|so|dylib|bat|cmd)$")


def git(*a, check=True):
    r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode:
        sys.exit(f"git {a[0]}: {r.stderr.strip()}")
    return r.stdout.strip() if not r.returncode else None


def fetch(what):
    """Returns (commit to run, its base in main, the last commit of the author, a note)."""
    git("fetch", "-q", "origin", "main")
    main = git("rev-parse", "origin/main")
    if not what.isdigit():
        git("fetch", "-q", "origin", what)
        new = git("rev-parse", "FETCH_HEAD")
        return new, git("merge-base", main, new), new, ""
    if git("fetch", "-q", "origin", f"pull/{what}/merge", check=False) is not None:
        new = git("rev-parse", "FETCH_HEAD")
        return new, git("rev-parse", new + "^1"), git("rev-parse", new + "^2"), ""
    git("fetch", "-q", "origin", f"pull/{what}/head")
    new = git("rev-parse", "FETCH_HEAD")
    return new, git("merge-base", main, new), new, "It conflicts with main or is closed: this is the branch alone, without the latest main."


def remove(home):
    if (home / "code").exists():
        git("worktree", "remove", "--force", str(home / "code"), check=False)
    shutil.rmtree(home, ignore_errors=True)
    git("worktree", "prune")


def python_for(code):
    """Your packages, or new ones in the test copy when the pull request changes requirements.txt."""
    if (code / "requirements.txt").read_text("utf-8").split() == (ROOT / "requirements.txt").read_text("utf-8").split():
        return sys.executable
    print("requirements.txt is different: installing packages for the test copy")
    subprocess.run([sys.executable, "-m", "venv", str(code / ".venv")], check=True)
    py = str(code / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python"))
    subprocess.run([py, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", str(code / "requirements.txt")], check=True)
    return py


def settings():
    """The look and the model of your Efia. No keys, no proxy with a password, no chats."""
    try:
        mine = json.loads((ROOT / "data" / "settings.json").read_text("utf-8"))
    except (OSError, ValueError):
        mine = {}
    keep = {k: mine[k] for k in ("language", "theme", "base_url", "num_ctx") if k in mine}
    if not str(mine.get("model", "")).startswith("api:"):
        keep["model"] = mine.get("model", "")
    if mine.get("proxy") == "tor":
        keep["proxy"] = "tor"
    return {"language": "en", **keep, "check_updates": False, "suggest_models": False}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1 or not re.fullmatch(r"\d+|[A-Za-z0-9][\w./-]*", args[0]):
        sys.exit(__doc__)
    what = args[0]
    home = Path(tempfile.gettempdir()) / f"efia-pr-{what.replace('/', '-')}"
    if "--clean" in sys.argv:
        remove(home)
        return print("Deleted:", home)
    new, base, last, note = fetch(what)
    read = next((a[9:] for a in sys.argv if a.startswith("--commit=")), "")
    if read and (len(read) < 7 or not last.startswith(read)):
        sys.exit(f"The last commit is {last[:9]}, not {read}: read the new code first.")
    code, data = home / "code", home / "data"
    if code.exists():  # a newer version of the same pull request: chats of the test copy stay
        git("worktree", "remove", "--force", str(code), check=False)
        shutil.rmtree(code, ignore_errors=True)
        git("worktree", "prune")
    git("worktree", "add", "-q", "--detach", str(code), new)
    files = git("diff", "--name-only", base, new).splitlines()
    print(f"{what}: {len(files)} files changed, last commit {last[:9]}" + (f"\n{note}" if note else ""))
    careful = [f for f in files if CAREFUL.search(f)]
    if careful:
        print("Read these with special care:\n  " + "\n  ".join(careful))
    data.mkdir(parents=True, exist_ok=True)
    if not (data / "settings.json").exists():
        (data / "settings.json").write_text(json.dumps(settings()), "utf-8")
    env = {**os.environ, "LOCALMIND_DATA": str(data), "ORIN_NO_MAINTENANCE": "1", "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1",
           "EFIA_TEST": f"PR {what}" if what.isdigit() else what}
    print("The test copy is open. Close its window to finish." if "--server" not in sys.argv else "Press Ctrl+C to stop.", flush=True)
    try:
        subprocess.run([python_for(code), str(code / "main.py"), *(["--server"] if "--server" in sys.argv else [])], cwd=code, env=env)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
