# 0010. While Tor is not ready

Status: accepted

## Problem

With Tor chosen but still downloading, or broken, a search waited for up to 90 seconds and then failed. On networks that block every torproject.org site Tor could not be downloaded at all.

## Behaviour

- When the model wants to go online and Tor is not connected, the chat says so at once and offers two buttons. **Search without Tor**: this one answer goes directly, and the card warns that websites will see the address. **Wait for Tor**: the card shrinks and the line below shows the progress.
- Once Tor connects, the search goes on by itself, whatever was pressed before.
- If Tor does not work, the second button is **Try again**.
- Without a press nothing goes directly. The choice ends with the answer. Stop works as always.
- Tor is downloaded from torproject.org. If none of its sites opens, the same files are taken from a release of Efia on GitHub, and only if their sha256 is the one written in the code.
- Tor's builds for Apple chips come with a broken signature, and macOS kills them at once. After the sha256 check Efia signs them locally.

## Not included

A proxy of your own: if it is down, the search still shows an error. The list of recommended models waits for Tor as before.

## Criteria

- [x] C1. The search waits for the person → check: "Tor is down: the search waits for the person"
- [x] C2. One answer can go without Tor → check: "a button lets one answer go without Tor"
- [x] C3. It goes on once Tor connects → check: "the search goes on by itself once Tor connects"
- [x] C4. Tor comes from GitHub if need be → check: "Tor: taken from GitHub when torproject.org does not open"
- [x] C5. A changed file is not used → check: "Tor: a changed file from GitHub is refused"
- [x] C7. macOS accepts the signatures of Tor's programs → check: "Tor on a Mac has good signatures"
- [x] C8. A Tor that does not start says so, with the reason → check: "Tor: a program that does not start is not downloaded again and again"
- [ ] C6. Tor works on the author's MacBook → by hand: Settings → Tools, turn on Tor

## Plan

`_tor_or_direct` in `app/chat/agent.py`, `/api/chats/{id}/without-tor` in `app/server.py`, `askTor` in `static/app.js`, `COPY` in `app/system/tor.py`.

## Tasks

- [x] T1. The choice in the chat (C1, C2, C3)
- [x] T2. The copy on GitHub (C4, C5)
- [x] T4. The signature on a Mac (C7, C8)
- [ ] T3. Try on the MacBook (C6)
