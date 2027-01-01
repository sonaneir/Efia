# 0001. What Efia already does

Status: done

## Problem

Efia was written before it had specs. This page records the behaviour that later changes must keep.

## Behaviour

A desktop chat for local models with tools, skills, MCP servers and its own small web server. The [guide](../docs/guide.html) describes it for people.

## Not included

Pictures, video and sound: they need a graphics card and are checked by hand.

## Criteria

- [x] C1. Only Efia's own page can talk to its server → check: "no cookie: refused", "other website: refused", "foreign host name: refused", "our page: allowed"
- [x] C2. A failed answer stays visible in the chat but is not sent to the model → check: "error is kept in the chat", "failed answer is not sent to the model"
- [x] C3. Editing a message drops what came after it → check: "edit drops what came later"
- [x] C4. Stop also stops a running command → check: "stop also stops the command"
- [x] C5. Pictures and video frames reach a model that sees, a blind one is told about them → check: "picture reaches a model that sees", "a blind model is told about it instead", "video: frames with times"
- [x] C6. Skills: import, editing, calling with a slash, the model loads one itself → check: "import a zip made on a Mac", "nothing outside the folder", "skill called with /name", "the model loads a skill itself"
- [x] C7. MCP: own servers work, a crashed one starts again → check: "own server from the template works", "a crashed server is started again"
- [x] C8. The model cannot read Efia's settings with its keys → check: "settings are out of the model's reach"
- [x] C9. The window opens on every system → check: "Window: ok"

## Plan

Nothing to build.

## Tasks

- [x] T1. Write down what the checks already prove
