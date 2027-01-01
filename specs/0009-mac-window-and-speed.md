# 0009. Mac: the whole window, and faster answers

Status: accepted

## Problem

On a Mac an empty title bar lay above Efia's own header. A blue frame appeared around buttons. On an M1 with 8 GB even small models answered slowly: a context of 32,768 tokens took more memory than the model itself, and the model read the whole chat again before every answer.

## Behaviour

- The page fills the window. Right after the three system buttons stands the side panel's button, and it stays there when the panel is hidden; there is no logo. The whole top strip except its buttons moves the window, with a trackpad too, and a double click zooms it. In full screen no room is left for the buttons.
- A frame around a button appears only for those who walk with the Tab key, and it is grey.
- On a Mac the context is at most what fits in memory beside the model, and never below 6,144 tokens. The number in the settings is the upper limit.
- The beginning of a request stays the same within an hour, and the model reads it while it loads. After naming a chat, the Mac reads the chat back in at once.
- Any model can be deleted, the default one too: another one becomes the default. The list of models stays in place during a download.

## Not included

Fitting the context on PCs with a graphics card.

## Criteria

- [x] C1. The page is as tall as the window → check: "the page is as tall as the window"
- [x] C2. Buttons in the title bar work → check: "a button in the title bar answers a click"
- [x] C3. Full screen leaves no gap → check: "full screen: no room left for hidden buttons"
- [x] C10. The title bar moves the window → check: "the window moves when the title bar is pulled"
- [x] C11. The top of the side panel moves it too → check: "the window moves when the top of the side panel is pulled"
- [x] C12. The panel's button does not jump → check: "the panel's button stays in its place without the panel"
- [x] C4. No blue frame → check: "no frame around a button that got the focus by itself"
- [x] C5. The context fits → check: "Mac: the context shrinks to what fits beside the model"
- [x] C6. The beginning is the same every minute → check: "the beginning of a request is the same every minute"
- [x] C7. The default model can be deleted → check: "the default model can be deleted"
- [ ] C8. Answers are faster on a MacBook with 8 GB → by hand: compare the first word of the second answer before and after
- [x] C9. The list does not jump → by hand: Settings → Models during a download, scroll

## Plan

`app/system/macwindow.py`, `fit_ctx` and `_warm` in `app/models/models_manager.py`, `setRows` in `static/app.js`, `tests/check_mac.py`.

## Tasks

- [x] T1. Window (C1, C2, C3, C4, C10, C11, C12)
- [x] T2. Speed (C5, C6)
- [x] T3. Models (C7, C9)
- [ ] T4. Compare on the MacBook (C8)
