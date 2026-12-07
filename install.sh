#!/usr/bin/env bash
# Symlinks every skill in ./skills into Claude Code, Codex and Antigravity (same layout `npx skills add -g` uses).
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)/skills"
for target in "$HOME/.claude/skills" "$HOME/.codex/skills" "$HOME/.gemini/config/skills"; do
  mkdir -p "$target"
  for skill in "$SRC"/*/; do
    name="$(basename "$skill")"
    ln -sfn "${skill%/}" "$target/$name"
    echo "linked $name -> $target"
  done
done
