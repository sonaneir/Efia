# 0011. Memory

Status: accepted

## Problem

Every chat started from zero: people told the model their name, work and wishes again and again.

## Behaviour

- The model notes lasting facts about the person by itself: name, work, projects, preferences. “Remember…” and “forget…” work too. New chats know the notes.
- Every change is shown in the chat as a line, **Remembered**, **Corrected in memory** or **Forgotten**, with **Undo**. After Undo the model knows not to note it again.
- Settings → Memory lists the notes: add, edit, delete, forget everything, switch off. Switched off, nothing is noted or sent; the notes stay.
- Passwords, keys and card numbers are refused, whoever adds them. The model is told not to note anything from web pages, files and tools, and nothing about health, religion, politics or intimate life unless asked.
- One answer deletes at most two notes.
- Notes are short (300 characters) and take at most 4000 characters together, so small models keep room for the chat.
- They are kept in `data/memory.json` on this computer. With a model by API its provider sees them, and the settings say so.
- The language of the notes does not change the language of the answer.

## Not included

Searching old chats. Separate memory for projects.

## Criteria

- [x] C1. A fact is noted and shown → check: "the model remembers a fact, the chat shows it"
- [x] C2. New chats know it → check: "a new chat knows it"
- [x] C3. Correcting and undoing → check: "a note is corrected, and that can be undone", "undo takes the note back and the model knows", "several facts at once, each can be undone"
- [x] C4. No secrets → check: "passwords, keys and cards are not remembered", "nor when the model tries"
- [x] C5. The settings change it → check: "notes are edited and deleted in the settings", "everything can be forgotten", "switched off: nothing is sent or noted"
- [x] C6. It stays small and is not wiped by mistake → check: "the memory stays small", "one answer cannot wipe the memory", "a damaged memory file is kept aside"
- [x] C7. A chat is not read again because of a new note → check: "noting does not change the beginning of the same chat"
- [x] C8. The answer keeps the language of the question → check: "notes in another language do not change the language of the answer"
- [ ] C9. Small models use it sensibly → by hand: on the MacBook with a 4B model, say your name and work, open a new chat, ask who you are

## Plan

`app/chat/memory.py`: the file, limits, the list in the system prompt, the `remember` and `forget` tools. `/api/memory` and `/api/chats/{id}/note` in `app/server.py`. `addNote` and the Memory tab in `static/app.js`.

## Tasks

- [x] T1. Notes, limits and tools (C1, C2, C4, C6, C7, C8)
- [x] T2. The chat and the settings (C3, C5)
- [ ] T3. Try on the MacBook (C9)
