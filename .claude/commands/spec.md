---
description: Start or continue a feature from its specification
---
Work on this from a spec, following specs/README.md and specs/principles.md: $ARGUMENTS

1. Look in specs/ for a spec about it. If there is none, take the next number and create one from specs/template.md, add it to the table in specs/README.md.
2. Fill in Problem, Behaviour, Not included and Criteria. Ask the person only what you cannot decide from the code, the principles or what they said. Show them the behaviour and the criteria in their language and wait for a yes before writing code.
3. Set the status to `accepted`, write the Plan and the Tasks.
4. Do the tasks one by one. For every criterion write the check in tests/ first, when a program can check it.
5. Tick a criterion only after seeing it pass. Run tests/check_specs.py and tests/check.py. Set `done` when all are ticked.
6. Update docs/guide.html if people will notice the change.
