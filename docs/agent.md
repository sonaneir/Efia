# Installing Efia: instructions for an AI agent

Efia is a desktop chat for local AI models. The person asked you to install it on this computer.

1. Find out the system: Windows 10/11, macOS or Linux. Efia needs Python 3.11 or newer, on Windows also the Microsoft WebView2 runtime (Windows 11 already has it). If something is missing, tell the person and ask before installing it: winget on Windows, Homebrew on macOS, the system package manager on Linux. Do this first, because the setup scripts ask questions in the terminal when something is missing.
2. Get the files into the home folder:
   `git clone https://github.com/sonaneir/Efia.git`
   Without Git, download and unpack https://codeload.github.com/sonaneir/Efia/zip/refs/heads/main instead and name the folder `Efia`. If the folder is already there, run `git pull` in it and never delete its `data/` folder: the person's chats are in it.
3. In that folder run the setup, without administrator rights:
   - Windows: `powershell -ExecutionPolicy Bypass -File .\install_shortcuts.ps1`
   - macOS: `bash ./install_mac.sh`
   - Linux: `bash ./install_linux.sh`. If it lists missing system libraries, show the person the command for them: it needs their password.
4. If a step fails, read the error and `README.md` in that folder, fix the cause and try again. Do not change anything else on the computer.
5. Open Efia. Windows: `run.bat` in that folder. macOS: `open ~/Applications/Efia.app`. Linux: `./run.sh` in that folder or the applications menu.
6. Tell the person briefly where Efia is installed and how to open it, and what is left inside the app: the first screen helps to install Ollama if it is missing, and Settings → Models has the models that fit this computer.
