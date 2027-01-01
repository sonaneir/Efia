"""Checks that every spec in specs/ is complete and that the checks it names really exist."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECTIONS = ["Problem", "Behaviour", "Not included", "Criteria", "Plan", "Tasks"]
tests = "\n".join(p.read_text("utf-8") for p in (ROOT / "tests").glob("*.py") if p.name != Path(__file__).name)
tests += (ROOT / ".github/workflows/checks.yml").read_text("utf-8")
index = (ROOT / "specs/README.md").read_text("utf-8")
bad, count = [], 0

for f in sorted((ROOT / "specs").glob("[0-9]*.md")):
    text, say = f.read_text("utf-8"), lambda m: bad.append(f"{f.name}: {m}")
    if not re.match(r"# " + f.name[:4] + r"\. \S", text):
        say("the title must start with its number")
    status = (re.search(r"^Status: (\w+)$", text, re.M) or [0, ""])[1]
    if status not in ("draft", "accepted", "done", "dropped"):
        say(f"unknown status {status!r}")
    if [h for h in re.findall(r"^## (.+)$", text, re.M) if h in SECTIONS] != SECTIONS:
        say("sections must be: " + ", ".join(SECTIONS))
    row = next((r for r in index.splitlines() if f"({f.name})" in r), "")
    if not row.rstrip().endswith(f"| {status} |"):
        say("specs/README.md does not list it with the same status")
    criteria = re.findall(r"^- \[([ x])\] (C\d+)\. (.+)$", text, re.M)
    if not criteria:
        say("no criteria")
    for tick, n, rest in criteria:
        count += 1
        how = re.search(r"→ (check|by hand): (.+)$", rest)
        if not how:
            say(f"{n} does not say how it is checked")
        elif how[1] == "check" and tick == "x":
            names = re.findall(r'"([^"]+)"', how[2])
            for name in names or [""]:
                if not name or name not in tests:
                    say(f"{n}: there is no check {name!r}")
        if status == "done" and tick == " ":
            say(f"{n} is not proven, so the spec is not done")
        if status != "dropped" and not re.search(rf"^- \[[ x]\] T\d+\..*\b{n}\b", text, re.M) and f.name[:4] != "0001":
            say(f"{n} has no task")

print("\n".join(bad) or f"Specs: all good, {count} criteria")
sys.exit(bool(bad))
