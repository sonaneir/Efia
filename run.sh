#!/bin/bash
# Starts Efia on Linux and macOS. On the first run it sets everything up.
root="$(cd "$(dirname "$0")" && pwd)"
export PATH="$HOME/.local/bin:$PATH"  # MCP servers: npx, uvx
if [ ! -x "$root/.venv/bin/python" ]; then
  if [ "$(uname)" = Darwin ]; then "$root/install/mac.sh" || exit 1; else "$root/install/linux.sh" || exit 1; fi
fi
cd "$root" && mkdir -p data
[ -t 1 ] || exec >> data/localmind.log 2>&1
.venv/bin/python main.py "$@"
code=$?
# Qt stops the whole program when the system has no suitable graphics: use the browser then
if [ "$code" -ge 128 ] && [ "$code" -ne 130 ] && [ "$code" -ne 137 ] && [ "$code" -ne 143 ] && [ "$#" -eq 0 ]; then
  echo "The window could not be opened (code $code), opening Efia in the browser"
  exec .venv/bin/python main.py --browser
fi
exit "$code"
