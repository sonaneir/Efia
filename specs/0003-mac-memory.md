# 0003. Memory and load on a Mac

Status: accepted

## Problem

On a MacBook with 8 GB Efia showed only RAM, “5.6/8.0 GB”, and nothing about the processor. It looked as if no model would fit, which is not true: macOS keeps memory full on purpose and frees it when needed.

## Behaviour

- The header shows memory, processor and graphics load on all systems. In a narrow window on a PC only memory is shown.
- On a Mac the memory bar turns yellow or red by what macOS itself calls memory pressure, not by how full it looks.
- Pointing at it, and the list of suggested models, say how much memory models may take.
- A computer with little memory gets small models suggested, not an almost empty list.

## Not included

Video memory of AMD and Intel cards on Windows.

## Criteria

- [x] C1. Processor load is shown on every system → check: "processor load is a percentage"
- [x] C2. On a Mac memory for models and pressure are known → check: "Mac: memory for models and pressure are known"
- [x] C3. Graphics load of an Apple chip is read → check: "Mac: graphics load is read"
- [x] C4. 8 GB: small models are offered, huge ones are not → check: "8 GB Mac: small models are offered, huge ones are not"
- [ ] C5. The numbers agree with Activity Monitor → by hand: compare on the MacBook

## Plan

`app/system/osinfo.py` reads the numbers without administrator rights and new packages, `app/system/sysmon.py` sends them, `app/models/catalog.py` searches for small models when memory is short.

## Tasks

- [x] T1. Numbers (C1, C2, C3)
- [x] T2. Words and suggestions (C4)
- [ ] T3. Compare on the MacBook (C5)
