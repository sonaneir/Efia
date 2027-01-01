---
name: skill-creator
description: Creating a new skill or improving an existing one, when the user asks to make, change or fix a skill
---
# Creating and improving skills

A skill is a short instruction for a task that repeats. Another model will read it later without seeing this chat.

1. To improve a skill, first call `use_skill` with its name and read it. To make a new one from work done in this chat, take the steps and the user's corrections from the chat.
2. If the task or the wanted result is unclear, ask one short question. Otherwise go on.
3. Call `propose_skill` with:
   - `name`: lowercase words with hyphens, such as `meeting-notes`. The same name as before when improving.
   - `description`: one sentence that says what it does and when to use it. The model picks a skill by this sentence alone.
   - `instructions`: the whole text in Markdown. Numbered steps, the format of the result, mistakes to avoid. Under 60 lines. Only what a capable model would not do by itself.
4. The user sees the draft with a Save button. Do not repeat its text in the answer: say in one or two sentences what it does, or what has changed.

Built-in skills cannot be changed: propose a skill with a new name instead.
Write the skill in the language the user writes in.
