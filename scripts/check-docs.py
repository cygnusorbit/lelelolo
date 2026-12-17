#!/usr/bin/env python3
"""Consistency check for the lelelolo session-memory system.

  python3 scripts/check-docs.py                run all checks
  python3 scripts/check-docs.py --quiet        print only WARN/FAIL lines (used by the SessionStart hook)
  python3 scripts/check-docs.py --mark-synced  record that docs/MASTER_PLAN.md was re-uploaded to the claude.ai Project doc

Exit code 1 only when a FAIL is found; WARN never fails.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "docs" / "MASTER_PLAN.md"
STATUS = ROOT / "docs" / "STATUS.md"
SYNC_MARK = ROOT / "docs" / ".master-plan.synced"
README = ROOT / "readme.txt"

results = []


def add(level, msg):
    results.append((level, msg))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv):
    quiet = "--quiet" in argv

    if "--mark-synced" in argv:
        if not PLAN.is_file():
            print("FAIL: docs/MASTER_PLAN.md is missing")
            return 1
        SYNC_MARK.write_text(sha(PLAN) + "\n", encoding="utf-8")
        print("OK: recorded current docs/MASTER_PLAN.md as synced with the claude.ai Project doc")
        return 0

    for rel in ["CLAUDE.md", "docs/MASTER_PLAN.md", "docs/STATUS.md", "readme.txt",
                ".claude/settings.json", ".claude/hooks/session-start.sh"]:
        if (ROOT / rel).is_file():
            add("OK", rel + " exists")
        else:
            add("FAIL", rel + " is missing")

    claude_md = ROOT / "CLAUDE.md"
    if claude_md.is_file():
        text = claude_md.read_text(encoding="utf-8")
        for imp in ["@docs/STATUS.md", "@docs/MASTER_PLAN.md"]:
            if re.search(r"^" + re.escape(imp) + r"\s*$", text, re.M):
                add("OK", "CLAUDE.md imports " + imp)
            else:
                add("FAIL", "CLAUDE.md does not import " + imp + " on its own line")

    settings = ROOT / ".claude" / "settings.json"
    if settings.is_file():
        try:
            data = json.loads(settings.read_text(encoding="utf-8"))
            hooks = data.get("hooks", {}).get("SessionStart", [])
            cmds = [h.get("command", "") for g in hooks for h in g.get("hooks", [])]
            if any("session-start.sh" in c for c in cmds):
                add("OK", ".claude/settings.json has a SessionStart hook")
            else:
                add("FAIL", ".claude/settings.json has no SessionStart hook running session-start.sh")
        except ValueError as exc:
            add("FAIL", ".claude/settings.json is not valid JSON: " + str(exc))

    if STATUS.is_file() and README.is_file():
        m = re.search(r"^Last updated:\s*(\d{4}-\d{2}-\d{2})", STATUS.read_text(encoding="utf-8"), re.M)
        dates = re.findall(r"^\s+(\d{4}-\d{2}-\d{2})\s", README.read_text(encoding="utf-8"), re.M)
        if not m:
            add("FAIL", "docs/STATUS.md has no 'Last updated: YYYY-MM-DD' line")
        elif dates and max(dates) > m.group(1):
            add("WARN", "docs/STATUS.md (Last updated " + m.group(1) + ") is older than the newest readme.txt changelog entry (" + max(dates) + "): update STATUS.md")
        else:
            add("OK", "docs/STATUS.md is not older than the changelog")

    if PLAN.is_file():
        if not SYNC_MARK.is_file():
            add("WARN", "docs/MASTER_PLAN.md was never marked as synced: re-upload it to the claude.ai Project doc, then run: python3 scripts/check-docs.py --mark-synced")
        elif SYNC_MARK.read_text(encoding="utf-8").strip() != sha(PLAN):
            add("WARN", "docs/MASTER_PLAN.md changed since the last Project sync: re-upload it to the claude.ai Project doc, then run: python3 scripts/check-docs.py --mark-synced")
        else:
            add("OK", "docs/MASTER_PLAN.md matches the last Project sync")

    for name in ["lelelolo-vendor", "lelelolo-driver", "lelelolo-customer"]:
        folder = ROOT.parent / name
        if not folder.is_dir():
            continue
        for rel in ["CLAUDE.md", ".claude/settings.json"]:
            if (folder / rel).is_file():
                add("OK", name + "/" + rel + " exists")
            else:
                add("WARN", name + "/" + rel + " is missing: re-run .patch-backups/2026-12-10_01_session-memory-system.py")

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from check_names import run as run_names
    for level, msg in run_names():
        add(level, msg)

    failed = False
    for level, msg in results:
        if level == "FAIL":
            failed = True
        if quiet and level == "OK":
            continue
        print("[docs-check] " + level + ": " + msg)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
