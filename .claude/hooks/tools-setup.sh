#!/usr/bin/env bash
# SessionStart (nur Cloud-Sitzungen): Token-Spar-Werkzeuge bereitstellen (Nutzerwunsch 04.12.2026)
#   - rtk 0.49.0 (Rust Token Killer): verdichtet Ausgaben von git/ls/find/grep/Tests; Hook in .claude/settings.json (PreToolUse Bash)
#     Installer = gepruefte Kopie von github.com/rtk-ai/rtk install.sh (Version fest, SHA-256 der Release-Datei wird geprueft)
#   - graphify 0.9.126 (Code-Wissensgraph, lokal per tree-sitter, kein LLM): baut graphify-out/ im Hintergrund
#   - ponytail: Claude-Code-Plugin, in .claude/settings.json (enabledPlugins) eingetragen, braucht hier nichts
[ "${CLAUDE_CODE_REMOTE:-}" = "true" ] || exit 0
export PATH="$HOME/.local/bin:$PATH"
DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}"
if ! command -v rtk >/dev/null 2>&1; then
  RTK_VERSION=v0.49.0 RTK_INSTALL_DIR="$HOME/.local/bin" sh "$DIR/.claude/hooks/rtk-install.sh" >/dev/null 2>&1 || true
fi
if ! command -v graphify >/dev/null 2>&1 && command -v uv >/dev/null 2>&1; then
  uv tool install -q graphifyy==0.9.126 >/dev/null 2>&1 || true
fi
if command -v graphify >/dev/null 2>&1; then
  (cd "$DIR" && nohup graphify update . >/dev/null 2>&1 &) || true
fi
exit 0
