<div align="center">

<img src="static/icon.png" width="96" alt="Efia logo">

# Efia

**A desktop AI app that runs on your own computer.**<br>
Chat, web search, files, pictures, video and speech, with local models and no subscription.

<a href="https://github.com/sonaneir/Efia/actions/workflows/checks.yml"><img src="https://github.com/sonaneir/Efia/actions/workflows/checks.yml/badge.svg?branch=main" alt="Checks"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-55657f" alt="MIT license"></a>
<a href="#installation"><img src="https://img.shields.io/badge/Windows%20%7C%20macOS%20%7C%20Linux-55657f" alt="Windows, macOS and Linux"></a>

[Install](#installation) · [Guide](https://sonaneir.github.io/Efia/guide.html) · [Features](#features) · [Privacy](#privacy) · [Help](#troubleshooting) · [Contribute](CONTRIBUTING.md)

<a href="https://cdn.jsdelivr.net/gh/sonaneir/Efia@main/docs/trailer.mp4"><img src="docs/trailer.webp" width="880" alt="Efia trailer"></a>

<sub><a href="https://cdn.jsdelivr.net/gh/sonaneir/Efia@main/docs/trailer.mp4">Watch the trailer with sound</a> · 52 seconds</sub>

</div>

## What is Efia

Efia gives open models the kind of app that cloud assistants have. The model runs on your graphics card through [Ollama](https://ollama.com), searches the web when it needs to, works with your files, and draws, films and speaks. Your conversations stay on your computer and no account is needed.

It is for people who want a private assistant, want to use the hardware they already paid for, or prefer uncensored models. It finds the ones that fit your computer by itself. If a local model is not enough, online ones can be connected with your own key.

<table>
  <tr>
    <td width="33%" valign="top"><b>Searches the web</b><br><sub>Looks up anything that could have changed, opens the pages and shows where the answer came from.</sub></td>
    <td width="33%" valign="top"><b>Sees</b><br><sub>Pictures and video as input, with a model that can see.</sub></td>
    <td width="33%" valign="top"><b>Draws, films, speaks</b><br><sub>Pictures, video with sound, speech and dialogues, all computed on your machine.</sub></td>
  </tr>
  <tr>
    <td width="33%" valign="top"><b>Remembers you</b><br><sub>Notes your name, work and preferences, and knows them in new chats. Every note can be undone.</sub></td>
    <td width="33%" valign="top"><b>Learns your tasks</b><br><sub>Ask for a skill in the chat, look over the draft and save it. The format is the same as in Claude.</sub></td>
    <td width="33%" valign="top"><b>Connects to MCP servers</b><br><sub>Gives the model new tools. Servers made for Claude work too.</sub></td>
  </tr>
  <tr>
    <td width="33%" valign="top"><b>Reads your documents</b><br><sub>Drop in a PDF or a Word file and ask about it. The model names the page it took the answer from.</sub></td>
    <td width="33%" valign="top"><b>Built-in Tor</b><br><sub>Hides your address from search services and websites. A shield under the message box shows whether it works. If it does not, Efia asks before searching without it.</sub></td>
    <td width="33%" valign="top"><b>Looks after memory</b><br><sub>Shows RAM and video memory live, frees them when you change the chat or close the app.</sub></td>
  </tr>
</table>

<sub>The name comes from the Greek <i>ευφυΐα</i>, “intelligence”.</sub>

## Installation

### Ask your agent to install it

Using Claude Code, Codex, Cursor or another agent that can run commands? Paste this and let it do the work:

```text
Install Efia on this computer by following https://raw.githubusercontent.com/sonaneir/Efia/main/docs/agent.md
```

### Or paste one line

**Windows 10 and 11**, in PowerShell:

```powershell
irm https://raw.githubusercontent.com/sonaneir/Efia/main/install.ps1 | iex
```

**macOS and Linux**, in a terminal:

```bash
curl -fsSL https://raw.githubusercontent.com/sonaneir/Efia/main/install.sh | bash
```

Efia is put into the `Efia` folder in your home folder and appears in the Start menu, Launchpad or the applications menu. If Python or something else is missing, the installer asks before adding it.

<details>
<summary>By hand, with Git</summary>

```bash
git clone https://github.com/sonaneir/Efia.git
cd Efia
```

| System | Then run |
|:--|:--|
| Windows | `powershell -ExecutionPolicy Bypass -File .\install\windows.ps1` |
| macOS | `./install/mac.sh` |
| Linux | `./install/linux.sh` |

</details>

### What you need

| | Windows | macOS | Linux |
|:--|:--|:--|:--|
| **System** | 10 or 11 | Apple Silicon or Intel | Ubuntu 24.04, Debian 12, Fedora 37 or newer, Arch, openSUSE |
| **Status** | main platform | newer, in testing | new, in testing |
| **Python** | 3.11 or newer | 3.11 or newer | 3.11 or newer |
| **Graphics** | NVIDIA with 8 GB or more is best | shared memory of the Mac, from 8 GB | NVIDIA or AMD with 8 GB or more is best |

A chat model takes 3 to 40 GB of disk. Models also work without a suitable graphics card, only slower. On all three systems the installer, the server and the window are checked automatically with every change.

### First start

1. If Ollama is missing, press the button on the first screen: it downloads (about 2 GB), installs and starts it. On Linux Efia shows the command instead.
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
- Memory, processor and graphics load are shown at the top (video memory for NVIDIA, and AMD on Linux).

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

### Documents

Drop in a PDF, a Word file (`.docx`) or a text file and ask about it. The text is taken out on your computer. If a document is too long for the model's context, the chat says how many pages were read, and the model searches and reads the rest when a question needs it. Scanned pages go as pictures to a model marked “sees images”.

<img src="docs/screenshots/document.png" alt="A question about a lease in PDF, answered with page numbers">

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
- On a Mac this needs Apple Silicon, on Linux an x86-64 processor and a system as new as Ubuntu 24.04. Neither has been tested on real hardware yet.
- The LTX-2.5 weights come under the [LTX community license](https://github.com/Lightricks/LTX-2/blob/main/LICENSE-2_x), which restricts commercial use by large companies.

</details>

### Models

- The list shows whether a model is local or an API model, what it suits and what it can do.
- Once a day Efia looks for popular uncensored models on Hugging Face and picks a size for your hardware.
- Installed models update themselves. Those that Efia downloaded and that stay unused for 30 days are deleted, except the default one; models you installed yourself are never touched. The period can be changed and deletion can be turned off. Any model can be deleted by hand in **Settings → Models**.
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

### Memory

The model notes lasting facts about you, such as your name, work and preferences, and uses them in new chats. Every note is shown in the chat with an Undo button, and Settings → Memory lists them all. Passwords, keys and card numbers are not saved. The notes stay in `data/` on your computer; a model by API gets them together with your question.

### Skills

A skill is a folder with a `SKILL.md` instruction for a typical task, in the same format as Claude's. The model picks a suitable one itself, or you call it with `/`. Ask the model to make or improve a skill and save the draft with a button, write one in the app, or import a `.zip`. Official skills come with Efia and are read-only: make a copy to change one.

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/memory.png" alt="Notes about the person under an answer"></td>
    <td width="50%"><img src="docs/screenshots/draft.png" alt="A draft of a skill with the changed lines marked"></td>
  </tr>
  <tr>
    <td align="center"><sub>Every note is shown and can be undone</sub></td>
    <td align="center"><sub>A skill improved in the chat</sub></td>
  </tr>
</table>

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
| Web search, opening pages, the recommended models list | [Exa](https://exa.ai) or [Parallel](https://parallel.ai) (if neither answers, DuckDuckGo or Bing), websites, Hugging Face | yes, with Tor or a proxy |
| Downloading and updating models | Ollama, Hugging Face | no, Ollama does this |
| Downloading Ollama and the picture, video and sound models | GitHub, Hugging Face, ollama.com | no |
| Checking for a new version of Efia once a day (can be turned off), updating it | GitHub | yes, with Tor or a proxy |
| API models, if connected | their owner, including the message text | no |
| MCP servers, if connected | depends on the server | no |

**Tor is built in.** Turn it on in **Settings → Tools**; nothing else has to be installed. If your provider blocks it, Efia tries bridges, and if torproject.org does not open, it takes the same files from GitHub. The shield under the message box shows whether it works right now, and a click on it tells the reason if not. While Tor is not connected, the chat asks whether to wait or to search without it this once; by itself Efia never uses your address. Tor hides your IP but not the content of a query: a name or address in the search text still gives you away.

## Troubleshooting

- **No models in the list.** Start Ollama with the button on the first screen and download a model in **Settings → Models**.
- **A new model does not start.** It may need a newer Ollama: Efia checks this and offers an update button, or says that no version supports the model yet.
- **Answers are very slow.** The model does not fit into video memory. Pick one marked as fitting your graphics card.
- **Search finds nothing through Tor.** The search services limit free use. Try again a little later or set your own SearXNG in the settings.
- **The window does not open.** Run it in the browser: `.\run.bat --browser` on Windows, `./run.sh --browser` on macOS and Linux. Errors are written to `data/localmind.log`.

Something else? [Open an issue](https://github.com/sonaneir/Efia/issues/new/choose).

## Contributing

Bug reports, ideas and pull requests are welcome: [CONTRIBUTING.md](CONTRIBUTING.md) explains how to start a test copy and what is checked. Efia is written in Python (FastAPI, pywebview) and plain HTML, CSS and JS with no build step.

<details>
<summary>Map of the files</summary>

```
main.py                   window and server start
run.bat, run.sh           open Efia from a terminal
install.ps1, install.sh   one-line installers: download Efia, then run install/

app/
  server.py               API for the interface
  config.py               settings and folders
  update.py               the update button
  chat/                   a conversation
    agent.py                the loop: model → tools → model again
    builtin_tools.py        search, pages, files, commands
    skills.py               skills
    official-skills/        skills that come with Efia
    memory.py               notes about the person between chats
    documents.py            PDF, Word and text files in the chat
    pdf_worker.py           reads one PDF in a process of its own
    mcp_manager.py          MCP servers
    titles.py               chat names
  models/                 language models
    providers.py            answers from Ollama and OpenAI-compatible APIs
    models_manager.py       downloading, updating, deleting and unloading
    catalog.py              recommended models from Hugging Face
    model_traits.py         what a model is good at
    engine.py               which models the installed Ollama can run
  generate/               pictures, video and sound
    media.py                engines and models
    media_tools.py          the “draw” and “make a video” tools
    speech.py               speech and dialogues
  system/                 everything about the computer
    osinfo.py, sysmon.py    memory, processor and graphics card
    setup.py                installing and starting Ollama
    tor.py                  built-in Tor
    winexe.py, winloop.py   Windows: Efia.exe, a fix for the local server
    macicon.py              macOS: icon of Efia.app
    linuxdesk.py            Linux: menu entry and window

static/                   interface and translations
install/                  installers of each system: windows.ps1, mac.sh, linux.sh
examples/                 a sample MCP server
tests/                    checks: server, update button, window, specs
specs/                    what every feature must do, and the proof
docs/                     website with the guide
data/                     your chats and settings, never in git
```

</details>

## License

[MIT](LICENSE). Models, Ollama and Tor are downloaded separately and have their own licenses. Efia is an independent project and is not affiliated with Anthropic or Ollama.
