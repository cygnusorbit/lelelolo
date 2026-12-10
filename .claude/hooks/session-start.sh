#!/usr/bin/env bash
# SessionStart hook: prints the live status into every new Claude Code session.
# Works from the monorepo and from the placeholder folders (it finds the repo from its own location).
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

echo "=== LELELOLO SESSION START (auto-loaded by .claude/hooks/session-start.sh) ==="
echo "Project root: $ROOT"
echo "Master plan: docs/MASTER_PLAN.md | Live status: docs/STATUS.md | Rules: CLAUDE.md (all under the project root)"
echo "Do NOT ask the user questions these docs already answer. Your first reply must state the current phase and next step."
echo

if [ -f "$ROOT/docs/STATUS.md" ]; then
  cat "$ROOT/docs/STATUS.md"
else
  echo "WARNING: docs/STATUS.md is missing. Read docs/MASTER_PLAN.md section 15 instead."
fi
echo

if command -v python3 >/dev/null 2>&1 && [ -f "$ROOT/scripts/check-docs.py" ]; then
  python3 -I "$ROOT/scripts/check-docs.py" --quiet || true
fi
exit 0
