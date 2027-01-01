#!/bin/bash
# Installs Efia on Linux: Python environment in .venv and an entry in the applications menu.
# Run again after moving the folder. Nothing outside your home folder is changed without asking.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
venv="$root/.venv"

ask() {  # no terminal (a script runs us): never install system packages, unless EFIA_YES=1 says so
  [ "${EFIA_YES:-}" != 1 ] || return 0
  [ -t 0 ] || return 1
  read -r -p "$1 [Y/n] " a
  case "$a" in [Nn]*) return 1;; esac
}
# system packages: $1 apt, $2 dnf, $3 pacman, $4 zypper
packages() {
  local cmd=""
  if command -v apt-get >/dev/null; then cmd="sudo apt-get install -y $1"
  elif command -v dnf >/dev/null; then cmd="sudo dnf install -y $2"
  elif command -v pacman >/dev/null; then cmd="sudo pacman -S --needed $3"
  elif command -v zypper >/dev/null; then cmd="sudo zypper install -y $4"
  fi
  if [ -z "$cmd" ]; then echo "Install these packages with your package manager: $1"; return 1; fi
  echo "Needed: $cmd"
  ask "Run it now?" && $cmd
}
find_python() {
  for c in python3.14 python3.13 python3.12 python3.11 python3; do
    p="$(command -v "$c" || true)"
    if [ -n "$p" ] && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then echo "$p"; return; fi
  done
}

if [ ! -x "$venv/bin/python" ]; then
  py="$(find_python)"
  if [ -z "$py" ]; then
    packages "python3 python3-venv" "python3" "python" "python313" || true
    py="$(find_python)"
    [ -n "$py" ] || { echo "Efia needs Python 3.11 or newer. Install it and run this script again."; exit 1; }
  fi
  if ! "$py" -c 'import ensurepip, venv' 2>/dev/null; then  # Debian and Ubuntu keep this apart
    v="$("$py" -c 'import sys; print("python%d.%d-venv" % sys.version_info[:2])')"
    packages "$v" "python3" "python" "python3" || { echo "Install $v and run this script again."; exit 1; }
  fi
  echo "Creating the Python environment in $venv ..."
  "$py" -m venv "$venv"
fi
echo "Installing dependencies (about 200 MB, the window is drawn by Qt) ..."
"$venv/bin/python" -m pip install -q --disable-pip-version-check -r "$root/requirements.txt"

# Qt comes with pip, a few small system libraries do not
missing="$("$venv/bin/python" "$root/app/system/linuxdesk.py" check || true)"
if [ -n "$missing" ]; then
  echo "Missing system libraries: $missing"
  sound=libasound2t64; apt-cache show $sound >/dev/null 2>&1 || sound=libasound2  # renamed in newer Debian and Ubuntu
  packages "libxcb-cursor0 libxkbcommon-x11-0 libxcb-icccm4 libxcb-keysyms1 libxcb-image0 libxcb-render-util0 libxcb-xinerama0 libxcb-shape0 libxcb-xkb1 libxcb-randr0 libxcb-sync1 libxcb-xfixes0 libxcb-shm0 libxcb-util1 libdbus-1-3 libfontconfig1 libpulse0 libva2 libva-drm2 libnss3 $sound libegl1 libgl1 libxcomposite1 libxdamage1 libxrandr2 libxtst6 libxkbfile1" \
           "xcb-util-cursor libxkbcommon-x11 xcb-util-wm xcb-util-keysyms xcb-util-image xcb-util-renderutil xcb-util nss alsa-lib pulseaudio-libs libva libglvnd-egl libXcomposite libXdamage libXrandr libXtst libxkbfile" \
           "xcb-util-cursor libxkbcommon-x11 xcb-util-wm xcb-util-keysyms xcb-util-image xcb-util-renderutil xcb-util nss alsa-lib libpulse libva libglvnd libxcomposite libxdamage libxrandr libxtst libxkbfile" \
           "libxcb-cursor0 libxkbcommon-x11-0 mozilla-nss libasound2 libpulse0 libva2 libva-drm2 libxcb-util1 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libXcomposite1 libXdamage1 libXrandr2 libXtst6 libxkbfile1" \
    || true
  missing="$("$venv/bin/python" "$root/app/system/linuxdesk.py" check || true)"
  [ -z "$missing" ] || echo "Still missing: $missing. Until they are there, Efia opens in your browser instead of its own window."
fi

"$venv/bin/python" "$root/app/system/linuxdesk.py" install
chmod +x "$root/run.sh"

if ! command -v ollama >/dev/null; then
  echo
  echo "Ollama runs the models and is not installed yet. Its official installer asks for your password (sudo):"
  echo "  curl -fsSL https://ollama.com/install.sh | sh"
  if [ "${EFIA_YES:-}" != 1 ] && ask "Run it now?"; then curl -fsSL https://ollama.com/install.sh | sh; fi
fi
echo "Done. Open Efia from the applications menu or run: $root/run.sh"
