# Specs

Efia is developed from specifications: first we agree on what should happen, then write the code, then prove that it happens.

| Step | Result | Done when |
|:--|:--|:--|
| 1. **Spec** | `specs/NNNN-name.md` from [the template](template.md): the problem, behaviour, criteria | someone who did not write it can tell whether the feature works |
| 2. **Plan** | the “Plan” section: files, risks, what happens on each system | no open questions are left |
| 3. **Tasks** | the “Tasks” list, each small enough for one commit | every criterion is covered by a task |
| 4. **Code** | the change, with a check for each criterion written first where possible | `tests/check.py` passes |
| 5. **Proof** | each criterion names its check, status becomes `done` | `tests/check_specs.py` and “All checks” are green |

**When a spec is needed:** a new feature, or a change in how something behaves for people. **Not needed:** a bug fix that restores what a spec already says, texts, translations, refactoring. If a bug shows that a spec is silent or wrong, fix the spec in the same pull request.

A spec can be its own pull request, which is best for large ideas: it is cheaper to argue about a page of text than about code. Small ones come together with the code.

## Rules

- The [principles](principles.md) stand above any spec.
- Numbers only grow and are never reused. Status: `draft`, `accepted`, `done`, `dropped`.
- A criterion looks like `- [x] C1. What is true → check: "name of the check"`. The name is the one in `tests/`, and GitHub verifies that it exists. What a program cannot check is written as `→ by hand: how`. `[x]` means proven, `[ ]` means not yet.
- A `done` spec describes how Efia works now. When behaviour changes, change the spec.

## All specs

| | Spec | Status |
|:--|:--|:--|
| 0001 | [What Efia already does](0001-baseline.md) | done |
| 0002 | [Models that need a newer Ollama](0002-newer-ollama.md) | accepted |
| 0003 | [Memory and load on a Mac](0003-mac-memory.md) | accepted |
| 0004 | [Linux](0004-linux.md) | accepted |
| 0005 | [Website and one-line install](0005-website-install.md) | accepted |
| 0006 | [Theme button](0006-theme-button.md) | done |
| 0007 | [Fresh prompts](0007-fresh-prompts.md) | done |
| 0008 | [Search that finds, and an honest proxy label](0008-search-and-proxy.md) | done |
| 0009 | [Mac: the whole window, and faster answers](0009-mac-window-and-speed.md) | accepted |
| 0010 | [While Tor is not ready](0010-while-tor-is-not-ready.md) | done |
| 0011 | [Memory](0011-memory.md) | accepted |
| 0012 | [Skills: official ones, drafts and updates](0012-skills-update.md) | done |
| 0013 | [Documents in the chat](0013-documents.md) | accepted |
