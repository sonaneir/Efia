# 0012. Skills: official ones, drafts and updates

Status: done

## Problem

A skill could only be written by hand or imported. To update one, people had to delete it first. The skill that comes with Efia could be changed or deleted, which also blocked updates of a copy made with git.

## Behaviour

- Skills that come with Efia are marked **official**. They can be opened, switched off and copied, but not changed or deleted. They are updated together with Efia.
- Asked in the chat, the model drafts a new skill or changes to one of the user's skills. The chat shows the text, for changes line by line, with **Save** and **Don't save**. Nothing is saved without a press. A draft does not overwrite a skill that was changed after it was made.
- Importing a skill that exists asks whether to update it, then replaces its files. If something fails, the old ones come back.
- An official skill that an older version kept in the user's folder: an untouched copy is removed, a changed one becomes the user's own `…-copy`, and the official one is switched off.
- With the official `skill-creator` switched off the model does not draft skills.

## Not included

A catalogue of skills from the internet. Extra files in drafts.

## Criteria

- [x] C1. Official skills are read-only → check: "official skills cannot be changed or deleted", "the model cannot change an official skill"
- [x] C2. A copy is the user's own → check: "a copy of an official skill is the user's own"
- [x] C3. Drafts are saved only by the button → check: "a skill from the chat is saved only by the button", "the button works once", "a declined change is not saved"
- [x] C4. Changes are visible and safe → check: "changes to a skill are shown line by line", "a draft does not overwrite a skill changed since then"
- [x] C5. Updating from a file → check: "a skill is updated with a newer file, after asking"
- [x] C6. Older versions → check: "an old copy of an official skill: untouched is removed, changed is kept"

## Plan

Official skills in `app/chat/official-skills`, the rest in `app/chat/skills.py`, `/api/skills/{name}/copy` and `/api/chats/{id}/note` in `app/server.py`.

## Tasks

- [x] T1. Official skills and copies (C1, C2, C6)
- [x] T2. Drafts in the chat (C3, C4)
- [x] T3. Updating from a file (C5)
