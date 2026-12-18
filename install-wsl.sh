#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
MAC_INSTALLER="$SCRIPT_DIR/install-mac.sh"

if [[ ! -f "$MAC_INSTALLER" ]]; then
    echo "install-mac.sh not found; is this repo intact?" >&2
    exit 1
fi

# Default the target to the WSL home directory so a checkout on a
# Windows-mounted drive (e.g. /mnt/c/Users/<you>/.agents) still installs
# into the Linux filesystem where Devin CLI expects it.
exec "$MAC_INSTALLER" "${1:-$HOME}"
