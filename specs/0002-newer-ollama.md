# 0002. Models that need a newer Ollama

Status: accepted

## Problem

On a MacBook Efia suggested a fresh model, downloaded it, and it did not start: “unknown model architecture: 'dory2'”. The message told the person to update Ollama by hand. In truth no version of Ollama could run that model yet.

## Behaviour

- Suggested models are only those that some released Ollama can run.
- A suggested model that needs a newer Ollama than the installed one shows **Needs newer Ollama** instead of the download button.
- When a model does not start because of its format, the chat says so in the person's language and offers one of two things: **Update Ollama / Later** if the newest version helps, or **Pick a model / Later** if no version does.
- **Update Ollama** downloads it from ollama.com, verifies the signature, closes the old one and replaces it, with progress in the same place. If replacing fails, the old one comes back.
- While an answer or a model download is running, the update does not start.
- On Linux the update needs a password, so Efia shows the command. Ollama on another computer: Efia says to update it there.
- Without internet nothing is hidden and nothing is promised. With Tor or a proxy on, the requests go through it.

## Not included

Updating Ollama without being asked.

## Criteria

- [x] C1. Three cases are told apart: runs, needs an update, not supported yet → check: "model format: runs / needs an update / not supported yet"
- [x] C2. The message names the format and shows no raw error → check: "unknown format: the message names it"
- [x] C3. The installed version is known → check: "Ollama version is reported"
- [x] C4. A failed replacement brings the old Ollama back → check: "Ollama is replaced", "a failed replacement brings the old one back"
- [ ] C5. The button updates a real Ollama on Windows → by hand: press it with an older version, then send a message
- [ ] C6. The same on a Mac → by hand: as C5

## Plan

`app/models/engine.py` reads which llama.cpp is inside an Ollama release and which formats that llama.cpp lists, and keeps the answer in `data/`. `app/models/catalog.py` filters by it, `app/system/setup.py` replaces Ollama, `static/app.js` shows the buttons. Risk: the lists move to another place. Then the answer is “unknown” and Efia behaves as before.

## Tasks

- [x] T1. Formats of a version (C1)
- [x] T2. Suggestions and the message (C1, C2)
- [x] T3. Replacing Ollama (C3, C4)
- [ ] T4. Try on real computers (C5, C6)
