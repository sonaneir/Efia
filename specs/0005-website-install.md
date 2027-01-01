# 0005. Website and one-line install

Status: accepted

## Problem

Installing needed Git and several commands, and there was no place that explained every feature to a person who does not read a README.

## Behaviour

- The first page has one card with four tabs: **Ask your agent**, Windows, macOS, Linux. Each has one line to copy.
- The line for an agent points to `docs/agent.md`, which tells it the steps and when to ask.
- The one-line installers work without Git, never overwrite a folder that is not Efia, and keep `data/`.
- The guide covers every feature, has a search, works on a phone, in light and dark, and loads nothing from other websites.

## Not included

Translations of the website.

## Criteria

- [x] C1. The one-line installer gives a working copy on all three systems → check: "One-line installer"
- [x] C2. Works without Git → by hand: done on Windows with Git hidden from PATH
- [x] C3. Nothing is cut off at 390 px → by hand: open both pages at this width
- [ ] C4. The website is online → by hand: open https://sonaneir.github.io/Efia/

## Plan

Static files in `docs/`, served by GitHub Pages from `main`. `install.sh` and `install.ps1` download Efia and run the installer of the system.

## Tasks

- [x] T1. Installers (C1, C2)
- [x] T2. Pages (C3)
- [ ] T3. Turn on GitHub Pages (C4)
