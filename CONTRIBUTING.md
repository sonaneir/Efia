# Contributing

Bug reports, ideas and code are welcome. For anything bigger than a small fix, please open an issue first, so that no work is wasted.

## Set up

Fork the repository, clone your fork and run the installer: `install/windows.ps1` on Windows, `install/mac.sh` on macOS, `install/linux.sh` on Linux. Then start a separate copy that does not touch your own chats and settings, and open http://127.0.0.1:8799.

Windows (PowerShell):

```powershell
$env:LOCALMIND_DATA="$env:TEMP\efia-dev"; $env:LOCALMIND_PORT="8799"; $env:ORIN_NO_MAINTENANCE="1"
.venv\Scripts\python main.py --server
```

macOS and Linux:

```bash
LOCALMIND_DATA=/tmp/efia-dev LOCALMIND_PORT=8799 ORIN_NO_MAINTENANCE=1 .venv/bin/python main.py --server
```

There is no build step: change a file and reload the page (restart for Python files).

## Make a change

1. For a new feature or changed behaviour, start with a spec: [specs/README.md](specs/README.md). Fixes, texts and translations do not need one.
2. Create a branch from `main`: `git switch -c short-name`.
3. Make one change per pull request.
4. Run the checks. They need no models and no graphics card:

   ```
   .venv\Scripts\python tests\check.py        # Windows
   .venv/bin/python tests/check.py            # macOS, Linux
   ```

   After changing the updater, also run `tests/check_update.py`.
5. Open a pull request. GitHub installs Efia from scratch on Windows, macOS and Linux and runs the same checks. It can be merged when they are green.

## What happens next

1. If this is your first pull request here, GitHub waits with the checks until the maintainer has read the code. Every change is reviewed, the maintainer's own too.
2. The maintainer opens your change as a separate test copy, merged into the latest `main`, and looks at it: `python tests/try_pr.py <number>`. You can run the same to see it the way they will.
3. It is merged, or you get a comment about what to change. People receive it with the next release.

## Rules of the project

- **All three systems.** Nothing may depend on one computer, graphics card, path or user name.
- **Privacy.** With Tor or a proxy on, no request may go out directly. An error is better.
- **Languages.** Interface text in the code is Russian and serves as the key in `static/i18n.js`. Add every new text there in all languages, in the order en, uk, es, de, fr, pt, zh. A machine translation is fine, say so in the pull request. Everything the model reads is in English.
- **Design.** Calm and neutral, light and dark. No bright colours and no native dialogs.
- **Dependencies.** Only when there is no reasonable way without one.

More background is in [CLAUDE.md](CLAUDE.md) (in Russian), which Claude Code reads by itself.

## Releases

Efia updates itself from `main` when the number in `VERSION` there is higher than the installed one. The maintainer raises it when a change should reach people; please leave it alone in pull requests.

By contributing you agree that your work is published under the [MIT license](LICENSE).
