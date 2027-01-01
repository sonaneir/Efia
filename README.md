<div align="center">
  <img src="static/icon.png" width="88" alt="">
  <h1>Efia</h1>
  <p>A Claude Desktop-style chat for models that run on your own computer.<br>
  Searches the web, makes pictures and video, works with files, understands skills and MCP.</p>
  <p><sub>Efia comes from the Greek <i>ευφυΐα</i>, “intelligence”.</sub></p>
  <p>
    <a href="#ask-your-agent-to-install-it">Install with an agent</a> ·
    <a href="#installation">Installation</a> ·
    <a href="#features">Features</a> ·
    <a href="#privacy">Privacy</a> ·
    <a href="#troubleshooting">Troubleshooting</a> ·
    <a href="#development">Development</a>
  </p>
</div>

<div align="center">
  <a href="https://cdn.jsdelivr.net/gh/sonaneir/Efia@main/docs/trailer.mp4"><img src="docs/trailer.webp" width="880" alt="Efia trailer"></a>
  <p><sub><a href="https://cdn.jsdelivr.net/gh/sonaneir/Efia@main/docs/trailer.mp4">Watch the trailer with sound</a> (52 seconds)</sub></p>
</div>

![An answer with web search](docs/screenshots/chat.png)

Models are run by [Ollama](https://ollama.com). Conversations stay on your computer, and no account or subscription is needed. API models can be connected too.

## Ask your agent to install it

Using Claude Code, Codex, Cursor or another agent that can run commands on your computer? Paste this and let it do the work:

```text
Install Efia, a desktop chat for local AI models, on this computer.

1. Check the system: Windows 10/11 or macOS. Efia needs Git and Python 3.11 or newer, and on Windows also the Microsoft WebView2 runtime (Windows 11 already has it). If something is missing, tell me and ask before installing it (winget on Windows, Homebrew on macOS). Do this first: the install scripts ask questions in the terminal when something is missing.
2. Clone https://github.com/sonaneir/Efia.git into my home folder. If the folder is already there, run "git pull" in it instead and never delete its data/ folder.
3. In that folder run the installer, without administrator rights:
   Windows: powershell -ExecutionPolicy Bypass -File .\install_shortcuts.ps1
   macOS: ./install_mac.sh
4. If a step fails, read the error and the README.md in that folder, fix the cause and try again. Do not change anything else on my computer.
5. Open Efia. Windows: run.bat in that folder. macOS: open ~/Applications/Efia.app
6. Tell me briefly where it is installed and how to open it. Then remind me of the two steps inside the app: the button on the first screen installs Ollama if it is missing, and Settings -> Models has the models that fit my hardware.
```

Prefer to do it yourself? The steps are below.

## Installation

| | Windows | macOS |
|---|---|---|
| System | Windows 10 or 11 | Mac with Apple Silicon or Intel |
| Status | main platform | experimental, [not yet tested on a real Mac](CLAUDE.md#состояние-macos) |
| Python | 3.11 or newer | 3.11 or newer |
| Graphics | NVIDIA with 8 GB or more recommended | uses the Mac's shared memory |

Models also work without a suitable graphics card, only slower. One model takes roughly 5 to 40 GB of disk space.

### Windows

1. Download Efia (you need [Git](https://git-scm.com/downloads)) and run the installer:

   ```powershell
   git clone https://github.com/sonaneir/Efia.git
   cd Efia
   powershell -ExecutionPolicy Bypass -File .\install_shortcuts.ps1
   ```

   If Python or WebView2 is missing, the installer offers to install it.

2. Open **Efia** from the Start menu or the desktop.

To keep it on the taskbar, right-click the icon of the running app → **Pin to taskbar**. To start without shortcuts, use `run.bat`.

### macOS

1. Download Efia and run the installer:

   ```bash
   git clone https://github.com/sonaneir/Efia.git
   cd Efia
   ./install_mac.sh
   ```

   If Python is missing, the script offers to install it with Homebrew or opens python.org.

2. Open **Efia** from Launchpad or Spotlight.

### Updating

The version is shown at the bottom left. When there is a newer one, **Update to …** appears in its place: one click downloads it and restarts Efia. Chats, settings and models stay. Click the version number to check right away. If something goes wrong, the previous version comes back.

### Ollama and the first model

If Ollama is missing or not running, Efia says so on its first screen. One button downloads (about 2 GB), installs and starts it.

Then open **Settings → Models** and download a model from the list. It marks the models that fit entirely into your graphics card: those are the fastest. Any other Ollama model works too, for example `qwen3:8b`.

### Updating

Close Efia, run `git pull` in its folder and run the install script again. Chats and settings are kept.

## Features

### Chat

- You always see what is happening and for how long: loading the model, searching the web, writing. The time and speed stay under the answer.
- You can write the next message without waiting: it is queued or sent right away. `Esc` stops the answer.
- The ring next to the input shows how much of the context is used and when it is time for a new chat.
- Chats are named by meaning, not by their first words. A name you give is never changed.
- Chats can be searched, pinned, renamed and saved as Markdown. A sent message can be edited.
- RAM and video memory use is shown at the top (video memory for NVIDIA only).

![The model searches the web while the next message waits in the queue](docs/screenshots/live.png)

### Show it a picture or a video

Drop files into the window, paste them, or press **+**. A video is turned into up to 16 frames with their times, so the model sees what happens but does not hear the sound. This needs a model marked “sees images”; if the chosen one cannot, Efia says so before you send and offers another.

### Pictures, video and sound

Ask “draw…”, “make a video…”, “read this aloud”, “voice a dialogue between…” or “make the sound of rain” and the result appears in the chat. Everything is computed on your machine. Results can be saved or redone, and a picture can be animated.

| | Model | One-time download | On an RTX 5070 Ti 16 GB |
|---|---|---|---|
| Pictures up to 1280×720 or 1024×1024 | Z-Image Turbo | about 10 GB | 10–20 seconds |
| Silent video up to 5 seconds | FastWan 2.2 5B | about 13 GB | 20–60 seconds |
| Video with speech, effects and music up to 10 seconds; standalone sounds up to 15 | LTX-2.5 | about 32 GB | 45–100 seconds, sounds 30 |
| Speech and dialogues in 30 languages | VoxCPM2 | about 3.6 GB | 5–10 seconds per line |

Models are downloaded at the press of a button when first needed, or in **Settings → Models**. The chat model leaves memory while drawing, so the next answer starts with a pause. Lighter versions are used on cards with less than 10 GB. On a Mac this needs Apple Silicon and has not been tested yet.

For a dialogue the chat model describes a voice for each character, and the character keeps it for the whole recording. The LTX-2.5 weights come under the [LTX community license](https://github.com/Lightricks/LTX-2/blob/main/LICENSE-2_x), which restricts commercial use by large companies.

![A video with speech and sound](docs/screenshots/video.png)

| A picture | A dialogue in two voices |
|---|---|
| ![A picture in the chat](docs/screenshots/images.png) | ![A voiced dialogue with its text](docs/screenshots/dialogue.png) |

### Tools

The model decides when to search the web, open a page, or read or write a file in the workspace folder. Each tool can be switched off with a button under the input. Running terminal commands is off by default.

### Models

- The list shows whether a model is local or an API model, what it suits and what it can do.
- Once a day Efia looks for popular uncensored models on Hugging Face and picks a size for your hardware.
- Installed models update themselves. Those that Efia downloaded and that stay unused for 30 days are deleted, except the default one; models you installed yourself are never touched. The period can be changed and deletion can be turned off.
- Memory is freed when you switch to a chat with another model or close the app.
- Besides Ollama you can connect several other providers at once in **Settings → Connection**. Local programs (LM Studio, llama.cpp, vLLM, Jan, KoboldCpp) are found automatically while they run. Online services (OpenRouter, OpenAI, Google Gemini, Mistral, DeepSeek, Groq, xAI) need your key and receive the conversation.

| Choosing a model | Recommended models |
|---|---|
| ![Choosing a model](docs/screenshots/models.png) | ![Recommended models](docs/screenshots/catalog.png) |

| Providers | Models for pictures, video and sound |
|---|---|
| ![Provider settings](docs/screenshots/providers.png) | ![Packs for pictures, video and sound](docs/screenshots/packs.png) |

### Skills and MCP

A skill is a folder with a `SKILL.md` instruction for a typical task, in the same format as Claude's. The model picks a suitable one itself, or you call it with `/`. Skills can be created in the app or imported from a `.zip`.

MCP servers give the model new tools. In **Settings → MCP** there are two ways:

- **Connect** an existing one: paste its command or address. Servers made for Claude work too, and the settings file has the same format as in Claude Desktop.
- **Create your own**: Efia writes a working Python example and opens it in an editor. Every function marked `@mcp.tool()` becomes a tool, and saving restarts the server. Nothing has to be installed.

```python
@mcp.tool()
def door_code(room: str) -> str:
    """Get the door code of an office room by its name."""
    return CODES[room]
```

A server is an ordinary program with access to your computer, so connect only the ones you trust. One more example: [`examples/demo_mcp_server.py`](examples/demo_mcp_server.py).

![Skills via /](docs/screenshots/skills.png)

### Appearance and languages

The theme is light, dark or the same as in the system: the button at the bottom left switches it. The sidebar can be hidden with the button at the top or `Ctrl+B`. The language is chosen on the first start (English by default) and can be changed with the button at the bottom left: English, Русский, Українська, Español, Deutsch, Français, Português, 中文.

![Light theme](docs/screenshots/light.png)

## Privacy

Chats, settings and API keys are stored in the `data/` folder on your computer. A local model does not send them anywhere.

This is what goes to the internet:

| What | Who sees it | Can your IP be hidden |
|---|---|---|
| Web search, opening pages, the recommended models list | search engine, websites, Hugging Face | yes, with Tor or a proxy |
| Downloading and updating models | Ollama, Hugging Face | no, Ollama does this |
| Downloading Ollama and the picture, video and sound models | GitHub, Hugging Face, ollama.com | no |
| Checking for a new version of Efia once a day (can be turned off), updating it | GitHub | yes, with Tor or a proxy |
| API models, if connected | their owner, including the message text | no |
| MCP servers, if connected | depends on the server | no |

**Tor is built in.** Turn it on in **Settings → Connection**; nothing else has to be installed. If your provider blocks it, Efia tries bridges. While Tor is not connected, search returns an error instead of using your address. Tor hides your IP but not the content of a query: a name or address in the search text still gives you away.

## Troubleshooting

- **No models in the list.** Start Ollama with the button on the first screen and download a model in **Settings → Models**.
- **A new model does not start.** Update Ollama: an old version does not know new formats.
- **Answers are very slow.** The model does not fit into video memory. Pick one marked as fitting your graphics card.
- **Search finds nothing through Tor.** Some search engines limit Tor addresses. Try again or set your own SearXNG in the settings.
- **The window does not open.** Run it in the browser: `.\run.bat --browser` on Windows, `.venv/bin/python main.py --browser` on a Mac. Errors are written to `data/localmind.log`.

## Development

Python (FastAPI, pywebview) and plain HTML/CSS/JS with no build step. Run `.venv\Scripts\python tests\check.py` (on a Mac `.venv/bin/python tests/check.py`) after a change. Decisions, rules and test commands are in [CLAUDE.md](CLAUDE.md) (in Russian), which Claude Code also reads by itself.

```
main.py                 window and server start
app/server.py           API for the interface
app/agent.py            the loop: model → tools → model again
app/providers.py        answers from Ollama and OpenAI-compatible APIs
app/builtin_tools.py    search, pages, files, commands
app/models_manager.py   downloading, updating, deleting and unloading models
app/catalog.py          recommended models from Hugging Face
app/media.py            engines and models for pictures, video and sound
app/speech.py           speech and dialogues
app/winexe.py           Efia.exe for Windows
app/media_tools.py      the “draw” and “make a video” tools
app/titles.py           chat names
app/setup.py            installing and starting Ollama
app/tor.py              built-in Tor
app/update.py           the update button
app/osinfo.py           memory and graphics card on different systems
app/skills.py           skills
app/mcp_manager.py      MCP servers
static/                 interface and translations
tests/check.py          checks of the server part, no models needed
tests/check_update.py   checks of the update button
data/                   your chats and settings, never in git
```
