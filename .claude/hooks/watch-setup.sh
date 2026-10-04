#!/usr/bin/env bash
# SessionStart: macht den /watch-Skill in Cloud-Sitzungen bereit (ffmpeg + lokale Engine, keine Cookies, keine Logins).
# Laeuft nur in Claude-Code-Cloud-Sitzungen; auf dem eigenen Rechner wird nichts installiert.
[ "${CLAUDE_CODE_REMOTE:-}" = "true" ] || exit 0
if ! command -v ffprobe >/dev/null 2>&1 && command -v apt-get >/dev/null 2>&1; then
  (apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq ffmpeg) >/dev/null 2>&1 || true
fi
SK="${CLAUDE_PROJECT_DIR:-$(pwd)}/.claude/skills/watch/scripts/setup.py"
if [ -f "$SK" ] && [ ! -f "$HOME/.config/watch/.env" ]; then
  python3 "$SK" --engine local >/dev/null 2>&1 || true
  python3 "$SK" --backend none --detail balanced >/dev/null 2>&1 || true
fi
exit 0
