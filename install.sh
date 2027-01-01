#!/bin/bash
# One-line installer for macOS and Linux:
#   curl -fsSL https://raw.githubusercontent.com/sonaneir/Efia/main/install.sh | bash
# Puts Efia into ~/Efia (another place: EFIA_DIR=...) and runs the installer for this system.
set -euo pipefail
main() {
  repo="${EFIA_REPO:-https://github.com/sonaneir/Efia}"
  dir="${EFIA_DIR:-$HOME/Efia}"
  # on a fresh Mac "git" only opens a window that offers developer tools
  git_works() { if [ "$(uname)" = Darwin ]; then xcode-select -p >/dev/null 2>&1 || [ -x /opt/homebrew/bin/git ] || return 1; fi; command -v git >/dev/null; }

  if [ -f "$dir/main.py" ]; then
    echo "Efia is already in $dir, setting it up again. New versions come with the update button in the app."
  elif [ -e "$dir" ] && [ -n "$(ls -A "$dir" 2>/dev/null)" ]; then
    echo "$dir exists and is not Efia. Choose another place: EFIA_DIR=/path bash install.sh"; exit 1
  elif git_works; then
    echo "Downloading Efia into $dir ..."
    git clone -q "$repo" "$dir"
  else
    echo "Downloading Efia into $dir ..."
    tmp="$(mktemp -d)"
    curl -fsSL "https://codeload.github.com/sonaneir/Efia/tar.gz/refs/heads/main" | tar -xz -C "$tmp"
    mkdir -p "$(dirname "$dir")"; [ ! -d "$dir" ] || rmdir "$dir"
    mv "$tmp"/Efia-* "$dir"
  fi

  case "$(uname)" in
    Darwin) script=install/mac.sh ;;
    Linux) script=install/linux.sh ;;
    *) echo "This script is for macOS and Linux. On Windows use install.ps1."; exit 1 ;;
  esac
  # with "curl | bash" the input is this script, so questions are asked through the terminal itself
  if { true < /dev/tty; } 2>/dev/null; then bash "$dir/$script" < /dev/tty; else bash "$dir/$script" < /dev/null; fi
}
main
