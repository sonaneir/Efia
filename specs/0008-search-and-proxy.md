# 0008. Search that finds, and an honest proxy label

Status: done

## Problem

The model asked for the latest Python and got help pages for Windows: DuckDuckGo answers programs with a captcha, and Bing gives them random links. On a Mac Tor did not install, yet the message box said that everything went through the proxy.

## Behaviour

- Search asks Exa, then Parallel: services open to AI programs without a key. DuckDuckGo and Bing are a reserve, and their links are dropped when they have nothing in common with the query. Efia does not get around captchas.
- When nobody answers, the model is told that the search failed and not to guess. An own SearXNG still replaces all of them.
- Under the message box stands what is true now: connecting, working or not working. A click opens the settings, with the reason and “Try again”. Nothing goes directly by itself while the proxy is down ([0010](0010-while-tor-is-not-ready.md)).
- Tor: a broken copy is downloaded again, a busy port is replaced by a free one, and the system's `curl` is tried when the usual way to download fails.

## Not included

Search services that need a key.

## Criteria

- [x] C1. Results are read → check: "search: results are read"
- [x] C2. Links beside the point never reach the model → check: "search: links that are not about the query are dropped"
- [x] C3. One service refuses, the next one answers → check: "search: the next service answers when the first refuses"
- [x] C4. Nobody answers: no guessing → check: "search: when nobody answers, the model is told not to guess"
- [x] C5. A dead proxy is shown as dead → check: "a proxy that is down is shown as down"
- [x] C6. Tor that stopped is not shown as connected → check: "Tor: a stopped program is not shown as connected"
- [x] C7. A failed download says why → check: "Tor: a failed download says why"
- [x] C8. A damaged copy does not stay → check: "Tor: a damaged copy is downloaded again"
- [x] C9. A busy port is no obstacle → check: "Tor: a busy port is not used"

## Plan

`app/chat/search.py`, `app/system/tor.py`, `/api/proxy` in `app/server.py`, the label in `static/app.js`.

## Tasks

- [x] T1. Search (C1, C2, C3, C4)
- [x] T2. Tor and the label (C5, C6, C7, C8, C9)
