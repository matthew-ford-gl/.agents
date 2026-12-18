#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
MAC_UNINSTALLER="$SCRIPT_DIR/uninstall-mac.sh"

if [[ ! -f "$MAC_UNINSTALLER" ]]; then
    echo "uninstall-mac.sh not found; is this repo intact?" >&2
    exit 1
fi

# Default the target to the WSL home directory so a checkout on a
# Windows-mounted drive (e.g. /mnt/c/Users/<you>/.agents) still uninstalls
# into the Linux filesystem where Devin CLI expects it.
exec "$MAC_UNINSTALLER" "${1:-$HOME}"
