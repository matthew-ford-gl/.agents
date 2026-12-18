#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
TARGET_DIR="${1:-$SCRIPT_DIR/..}"
TARGET_DIR=$(cd "$TARGET_DIR" && pwd)
DEVIN_DIR="$TARGET_DIR/.config/devin"

echo "Uninstalling agents and skills from $DEVIN_DIR"

shopt -s nullglob

for kind in agents skills; do
    source_root="$SCRIPT_DIR/$kind"
    [[ -d "$source_root" ]] || continue
    for source_dir in "$source_root"/*/; do
        name=$(basename "${source_dir%/}")
        target="$DEVIN_DIR/$kind/$name"
        if [[ -e "$target" || -L "$target" ]]; then
            rm -rf "$target"
            echo "Removed Devin $kind: $name"
        fi
    done
done

echo "Done."
