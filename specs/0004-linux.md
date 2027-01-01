# 0004. Linux

Status: accepted

## Problem

Efia had no installer and no instructions for Linux, and nobody had started it there.

## Behaviour

- `install/linux.sh` makes the Python environment and an entry in the applications menu. It names missing system packages and installs them only after a yes.
- Efia opens in its own window with the system's title bar. If the window cannot open, it opens in the browser.
- Starting Efia again shows the window that is already open.
- Tor, pictures, video and speech use builds for Linux on x86-64.
- Ollama needs a password to install, so Efia shows its official command.
- Memory of NVIDIA and AMD cards is shown.

## Not included

Packages for distributions (deb, rpm, Flatpak). Pictures and video on ARM.

## Criteria

- [x] C1. The installer leaves no missing libraries on a clean Ubuntu → check: "linuxdesk.py check"
- [x] C2. The window opens → check: "Window: ok"
- [x] C3. A second start does not open a second copy → check: "second start leaves at once:"
- [x] C4. An AMD card is read → check: "Linux: AMD card is read"
- [x] C5. Tor connects, and the picture and speech engines start → by hand: done once on Ubuntu 24.04 in GitHub Actions, 1 January 2027
- [ ] C6. Works on a real desktop with a graphics card → by hand: install, chat, draw a picture

## Plan

The window is drawn by Qt, which comes with pip, so it works on any distribution. `app/system/linuxdesk.py` holds everything that is special about Linux.

## Tasks

- [x] T1. Installer and menu entry (C1)
- [x] T2. Window and single copy (C2, C3)
- [x] T3. AMD, Tor, engines (C4, C5)
- [ ] T4. A real desktop (C6)
