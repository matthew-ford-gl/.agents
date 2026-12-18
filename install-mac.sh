#!/usr/bin/env bash
set -euo pipefail

TARGET_ARG=${1:-}

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
# Default to the parent of this .agents repo so a clone at ~/.agents installs
# into the user's home directory.
TARGET_DIR="${TARGET_ARG:-$SCRIPT_DIR/..}"
TARGET_DIR=$(cd "$TARGET_DIR" && pwd)

AGENTS_SOURCE="$SCRIPT_DIR/agents"
SKILLS_SOURCE="$SCRIPT_DIR/skills"

install_skill_dependencies() {
    local python_cmd
    if command -v python3 >/dev/null 2>&1; then
        python_cmd=$(command -v python3)
    elif command -v python >/dev/null 2>&1; then
        python_cmd=$(command -v python)
    else
        echo "Python 3 is required to install screenshot and browser-control dependencies." >&2
        return 1
    fi

    "$python_cmd" -m pip install \
        -r "$SKILLS_SOURCE/screenshot/requirements.txt" \
        -r "$SKILLS_SOURCE/browser-control/requirements.txt"
    "$python_cmd" -m playwright install chromium
}

install_azure_skills() {
    local lock_file="$SCRIPT_DIR/.skill-lock.json" python_cmd
    if ! command -v npx >/dev/null 2>&1; then
        echo "npx (Node.js) is required to install Azure skills from microsoft/azure-skills." >&2
        return 1
    fi
    npx --yes skills add microsoft/azure-skills -g -y -a universal -s '*'
    [[ -f "$lock_file" ]] || return 0
    python_cmd=$(command -v python3 || command -v python)
    "$python_cmd" - "$lock_file" "$SKILLS_SOURCE/.gitignore" <<'PY'
import json, sys
lock, out = sys.argv[1:3]
names = sorted(n for n, s in json.load(open(lock))["skills"].items() if s.get("source") == "microsoft/azure-skills")
open(out, "w", newline="\n").write("\n".join(["/.gitignore"] + [f"/{n}/" for n in names]) + "\n")
PY
}

echo "Installing agents and skills from $SCRIPT_DIR into $TARGET_DIR"
install_skill_dependencies
install_azure_skills

# Devin CLI reads agents/ and skills/ from this repo directly. Remove stale
# copies that would otherwise shadow them.
DEVIN_DIR="$TARGET_DIR/.config/devin"
shopt -s nullglob

for kind in agents skills; do
    source_root="$SCRIPT_DIR/$kind"
    [[ -d "$source_root" && -d "$DEVIN_DIR/$kind" ]] || continue
    for source_dir in "$source_root"/*/; do
        name=$(basename "${source_dir%/}")
        stale="$DEVIN_DIR/$kind/$name"
        if [[ -e "$stale" && ! -L "$stale" ]]; then
            rm -rf "$stale"
            echo "Removed stale Devin $kind copy: $name"
        fi
    done
done

echo "Done. Hooks: merge hooks/hooks.json into the \"hooks\" key of $DEVIN_DIR/config.json if not already present."
