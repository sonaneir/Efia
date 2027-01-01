<div align="center">

<img src="static/icon.png" width="96" alt="Efia logo">

# Efia

**A desktop AI app that runs on your own computer.**<br>
Chat, web search, files, pictures, video and speech, with local models and no subscription.

<a href="https://github.com/sonaneir/Efia/actions/workflows/checks.yml"><img src="https://github.com/sonaneir/Efia/actions/workflows/checks.yml/badge.svg?branch=main" alt="Checks"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-55657f" alt="MIT license"></a>
<a href="#installation"><img src="https://img.shields.io/badge/Windows%20%7C%20macOS-55657f" alt="Windows and macOS"></a>

[Install](#installation) · [Features](#features) · [Privacy](#privacy) · [Help](#troubleshooting) · [Contribute](CONTRIBUTING.md)

<a href="https://cdn.jsdelivr.net/gh/sonaneir/Efia@main/docs/trailer.mp4"><img src="docs/trailer.webp" width="880" alt="Efia trailer"></a>

<sub><a href="https://cdn.jsdelivr.net/gh/sonaneir/Efia@main/docs/trailer.mp4">Watch the trailer with sound</a> · 52 seconds</sub>

</div>

## What is Efia

Efia gives open models the kind of app that cloud assistants have. The model runs on your graphics card through [Ollama](https://ollama.com), searches the web when it needs to, works with your files, and draws, films and speaks. Your conversations stay on your computer and no account is needed.

It is for people who want a private assistant, want to use the hardware they already paid for, or prefer uncensored models. It finds the ones that fit your computer by itself. If a local model is not enough, online ones can be connected with your own key.

<table>
  <tr>
    <td width="33%" valign="top"><b>Searches the web</b><br><sub>Finds, opens and reads pages by itself, and shows where the answer came from.</sub></td>
    <td width="33%" valign="top"><b>Sees</b><br><sub>Pictures and video as input, with a model that can see.</sub></td>
    <td width="33%" valign="top"><b>Draws, films, speaks</b><br><sub>Pictures, video with sound, speech and dialogues, all computed on your machine.</sub></td>
  </tr>
  <tr>
    <td width="33%" valign="top"><b>Skills and MCP</b><br><sub>The same formats as in Claude. Create your own in the app.</sub></td>
    <td width="33%" valign="top"><b>Built-in Tor</b><br><sub>Hides your address from search engines and websites. If Tor is down, nothing gets out.</sub></td>
    <td width="33%" valign="top"><b>Looks after memory</b><br><sub>Shows RAM and video memory live, frees them when you change the chat or close the app.</sub></td>
  </tr>
</table>

<sub>The name comes from the Greek <i>ευφυΐα</i>, “intelligence”.</sub>

## Installation

| | Windows | macOS |
|:--|:--|:--|
| **System** | Windows 10 or 11 | Apple Silicon or Intel |
| **Status** | main platform | experimental: the installer and the server are checked automatically, the window has not been tried on a real Mac yet |
| **Python** | 3.11 or newer | 3.11 or newer |
| **Graphics** | NVIDIA with 8 GB or more recommended | uses the shared memory of the Mac |
| **Disk** | about 5 to 40 GB for one model | about 5 to 40 GB for one model |

Models also work without a suitable graphics card, only slower.

### Ask your agent to install it

Using Claude Code, Codex, Cursor or another agent that can run commands? Paste this and let it do the work:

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

### Or install it yourself

You need [Git](https://git-scm.com/downloads). If Python or WebView2 is missing, the installer offers to install it.

**Windows**

```powershell
git clone https://github.com/sonaneir/Efia.git
cd Efia
powershell -ExecutionPolicy Bypass -File .\install_shortcuts.ps1
```

Open **Efia** from the Start menu or the desktop. To keep it on the taskbar, right-click the icon of the running app → **Pin to taskbar**.

**macOS**

```bash
git clone https://github.com/sonaneir/Efia.git
cd Efia
./install_mac.sh
```

Open **Efia** from Launchpad or Spotlight.

### First start

1. If Ollama is missing, press the button on the first screen: it downloads (about 2 GB), installs and starts it.
2. Open **Settings → Models** and download a model. Those that fit entirely into your graphics card are marked, they are the fastest. Any other Ollama model works too, for example `qwen3:8b`.

### Updating

The version is at the bottom left. When there is a newer one, **Update to …** appears in its place: one click downloads it and restarts Efia. Chats, settings and models stay, and if something goes wrong, the previous version comes back.

## Features

### Chat

- You always see what is happening and for how long: loading the model, searching the web, writing. The time and speed stay under the answer.
- You can write the next message without waiting: it is queued or sent right away. `Esc` stops the answer.
- The ring next to the input shows how much of the context is used and when it is time for a new chat.
- Chats are named by meaning, not by their first words. A name you give is never changed.
- Chats can be searched, pinned, renamed and saved as Markdown. A sent message can be edited.
- RAM and video memory use is shown at the top (video memory for NVIDIA only).

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/live.png" alt="Searching while the next message waits in the queue"></td>
    <td width="50%"><img src="docs/screenshots/light.png" alt="The light theme"></td>
  </tr>
  <tr>
    <td align="center"><sub>Searching while the next message waits in the queue</sub></td>
    <td align="center"><sub>The light theme</sub></td>
  </tr>
</table>

The theme is light, dark or the same as in the system. The sidebar hides with `Ctrl+B`. The interface speaks English, Русский, Українська, Español, Deutsch, Français, Português and 中文.

### Pictures and video as input

Drop files into the window, paste them, or press **+**. A video is turned into up to 16 frames with their times, so the model sees what happens but does not hear the sound. This needs a model marked “sees images”. If the chosen one cannot, Efia says so before you send and offers another.

### Pictures, video and sound

Ask “draw…”, “make a video…”, “read this aloud”, “voice a dialogue between…” or “make the sound of rain” and the result appears in the chat. It can be saved or redone, and a picture can be animated.

| | Model | One-time download | On an RTX 5070 Ti 16 GB |
|---|---|---|---|
| Pictures up to 1280×720 or 1024×1024 | Z-Image Turbo | about 10 GB | 10–20 seconds |
| Silent video up to 5 seconds | FastWan 2.2 5B | about 13 GB | 20–60 seconds |
| Video with speech, effects and music up to 10 seconds; standalone sounds up to 15 | LTX-2.5 | about 32 GB | 45–100 seconds, sounds 30 |
| Speech and dialogues in 30 languages | VoxCPM2 | about 3.6 GB | 5–10 seconds per line |

<table>
  <tr>
    <td width="33%"><img src="docs/screenshots/video.png" alt="A video with speech and sound"></td>
    <td width="33%"><img src="docs/screenshots/images.png" alt="A picture"></td>
    <td width="33%"><img src="docs/screenshots/dialogue.png" alt="A dialogue in two voices"></td>
  </tr>
  <tr>
    <td align="center"><sub>A video with speech and sound</sub></td>
    <td align="center"><sub>A picture</sub></td>
    <td align="center"><sub>A dialogue in two voices</sub></td>
  </tr>
</table>

<details>
<summary>More about these models</summary>

- They are downloaded at the press of a button when first needed, or in **Settings → Models**. Lighter versions are used on cards with less than 10 GB.
- The chat model leaves memory while drawing, so the next answer starts with a pause.
- In a dialogue every character gets a voice made from a description and keeps it for the whole recording.
- On a Mac this needs Apple Silicon and has not been tested yet.
- The LTX-2.5 weights come under the [LTX community license](https://github.com/Lightricks/LTX-2/blob/main/LICENSE-2_x), which restricts commercial use by large companies.

</details>

### Models

- The list shows whether a model is local or an API model, what it suits and what it can do.
- Once a day Efia looks for popular uncensored models on Hugging Face and picks a size for your hardware.
- Installed models update themselves. Those that Efia downloaded and that stay unused for 30 days are deleted, except the default one; models you installed yourself are never touched. The period can be changed and deletion can be turned off.
- Memory is freed when you switch to a chat with another model or close the app.
- Besides Ollama you can connect several other providers at once in **Settings → Connection**. Local programs (LM Studio, llama.cpp, vLLM, Jan, KoboldCpp) are found automatically while they run. Online services (OpenRouter, OpenAI, Google Gemini, Mistral, DeepSeek, Groq, xAI) need your key and receive the conversation.

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/catalog.png" alt="Recommended models"></td>
    <td width="50%"><img src="docs/screenshots/models.png" alt="Choosing a model"></td>
  </tr>
  <tr>
    <td align="center"><sub>Recommended models</sub></td>
    <td align="center"><sub>Choosing a model</sub></td>
  </tr>
</table>

### Tools

The model decides when to search the web, open a page, or read or write a file in the workspace folder. Each tool can be switched off with a button under the input. Running terminal commands is off by default.

### Skills

A skill is a folder with a `SKILL.md` instruction for a typical task, in the same format as Claude's. The model picks a suitable one itself, or you call it with `/`. Skills can be created in the app or imported from a `.zip`.

### MCP servers

They give the model new tools. **Settings → MCP** has two ways:

- **Connect** an existing one: paste its command or address. Servers made for Claude work too, and the settings file has the same format as in Claude Desktop.
- **Create your own**: Efia writes a working Python example and opens it in an editor. Every function marked `@mcp.tool()` becomes a tool, and saving restarts the server.

```python
@mcp.tool()
def door_code(room: str) -> str:
    """Get the door code of an office room by its name."""
    return CODES[room]
```

A server is an ordinary program with access to your computer, so connect only the ones you trust. One more example: [`examples/demo_mcp_server.py`](examples/demo_mcp_server.py).

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/skills.png" alt="Skills via /"></td>
    <td width="50%"><img src="docs/screenshots/providers.png" alt="Connecting other providers"></td>
  </tr>
  <tr>
    <td align="center"><sub>Skills via /</sub></td>
    <td align="center"><sub>Connecting other providers</sub></td>
  </tr>
</table>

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

Something else? [Open an issue](https://github.com/sonaneir/Efia/issues/new/choose).

## Contributing

Bug reports, ideas and pull requests are welcome: [CONTRIBUTING.md](CONTRIBUTING.md) explains how to start a test copy and what is checked. Efia is written in Python (FastAPI, pywebview) and plain HTML, CSS and JS with no build step.

<details>
<summary>Map of the files</summary>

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

</details>

## License

[MIT](LICENSE). Models, Ollama and Tor are downloaded separately and have their own licenses. Efia is an independent project and is not affiliated with Anthropic or Ollama.
