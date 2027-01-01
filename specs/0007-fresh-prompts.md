# 0007. Fresh prompts on the start screen

Status: done

## Problem

The start screen always offered the same four prompts.

## Behaviour

- Four subjects stay in place: web, files, image, skills. The prompt of each is new on every new chat.
- Each subject has six prompts in random order; none repeats until all six were shown, and never twice in a row.
- After a restart the order is random again.

## Not included

Prompts made by the model: they would load it before the first question.

## Criteria

- [x] C1. Every new chat shows four other prompts → by hand: open several new chats in a row
- [x] C2. All prompts are translated into every language → by hand: each one is looked up in `static/i18n.js`
- [x] C3. Pressing a prompt puts exactly that text into the field → by hand: press it

## Plan

`static/app.js`: a shuffled deck for each subject. `static/i18n.js`: the texts.

## Tasks

- [x] T1. Decks and texts (C1, C2, C3)
