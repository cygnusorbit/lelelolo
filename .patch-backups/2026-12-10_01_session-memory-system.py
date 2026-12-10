#!/usr/bin/env python3
"""
Patch 2026-12-10_01: session memory system for lelelolo.

Creates CLAUDE.md, docs/STATUS.md, .claude hook + settings, scripts/check-docs.py,
pointer CLAUDE.md files in the 3 placeholder folders, and edits readme.txt,
package.json and .gitignore.

Run:   python3 ~/Desktop/lelelolo/.patch-backups/2026-12-10_01_session-memory-system.py
Other location: LELELOLO_ROOT=/path/to/lelelolo python3 <this file>

Safety: every target is validated BEFORE anything is written; any file that is
overwritten is first copied to .patch-backups/_originals/<timestamp>/.
Re-running is safe (idempotent). User-maintained files (CLAUDE.md, docs/STATUS.md)
are create-only and never overwritten.
Needs docs/MASTER_PLAN.md to exist already (the master copy of the design doc).
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(os.environ.get("LELELOLO_ROOT", Path.home() / "Desktop" / "lelelolo")).resolve()
STAMP = time.strftime("%Y%m%d-%H%M%S")
BACKUP_DIR = ROOT / ".patch-backups" / "_originals" / STAMP
SIBLINGS = ["lelelolo-vendor", "lelelolo-driver", "lelelolo-customer"]


def die(msg):
    print("ABORT: " + msg)
    sys.exit(1)


# ---------------------------------------------------------------- contents

CLAUDE_MD = r'''# lelelolo — project memory (auto-loaded every Claude Code session)

This file is read at the start of EVERY session. The two files imported at the bottom
are the master plan and the live status. They already answer most questions.

## Session start protocol (mandatory)
1. Treat docs/MASTER_PLAN.md and docs/STATUS.md as already-answered questions.
2. Your FIRST reply must begin with one line: "Loaded plan. Current phase: <phase>. Next step: <step>"
   taken from docs/STATUS.md. If you cannot fill it in, say the docs did not load and read them
   with the Read tool before doing anything else.
3. Never ask the user something the docs answer. Ask only about (a) "Open decisions" in
   docs/STATUS.md / MASTER_PLAN section 14, or (b) something that is truly missing from both docs.
4. If a hook printed "[docs-check] WARN" lines at session start, tell the user in your first reply.

## Project facts
- Product: nearby solo-vendor marketplace (map-first "Look Around"), launching in Bangkok first. Full detail in the plan.
- Code: ONE monorepo at ~/Desktop/lelelolo (npm workspaces + Turborepo). Apps: apps/customer, apps/vendor.
  Packages: tokens, types, ui, discovery, vendor-core, supabase, db-tests. SQL: supabase/migrations.
- ~/Desktop/lelelolo-customer, -vendor, -driver are unused placeholders (pointer files only).
- GitHub: https://github.com/cygnusorbit/lelelolo  ·  Dev test site: coming soon.
- Commands: npm install · npm run typecheck · npm test · npm run docs:check

## Working rules (from the user's Project instructions; follow all of them)
1. Supply in-place Python safe-patches (`cat << 'EOF' | python3`) using str.replace or re.sub.
2. Keep cross-browser compatibility (Chrome, Safari, Firefox, Edge).
3. Multi-phase tasks: give the plan and your best recommendation first, then WAIT for approval before patching.
4. Always use a Toggle-Slide button, never a check mark button.
5. Save every patch in ~/Desktop/lelelolo/.patch-backups/ so the user can run it with python3.
6. ALWAYS remind the user to update the changelog in readme.txt before pushing to git.
7. Every piece of code, command and patch goes in its own fenced code block with a language tag. A full patch is ONE block, never split. Explanations stay outside the block.
8. Before any patch: read the actual files first and quote the exact lines being changed. Never assume file structure.
9. Fix the root cause. After patching, search the whole project for the same pattern and fix every instance, or list the ones skipped and why.
10. Never hard-code values, silence errors, or special-case a test just to make it pass.
11. Patches verify themselves: abort with a clear message if the target text is not found exactly once, and back up the file before writing.
12. Test the patch and show the output. If it cannot be run, say so clearly.
13. End EVERY reply with two lists, "Verified" and "Not verified / risks", and say what the next move is and list the next phases.
14. If a task needs several phases, give the plan and recommendation first and wait for approval before patching.
15. Before any UI or logic change, search the docs and existing code for the established pattern and follow it. State which doc or file you followed.
16. Reuse existing components, CSS tokens and helpers (packages/tokens, packages/ui). No new variant of something that exists. Never hard-code colours, spacing, sizes or fonts outside the tokens.
17. When a decision changes (style, data source, rule), tell the user which doc to update so docs never fall behind code.
18. Never say you cannot access the user's computer without first trying a tool call. If a tool fails, show the exact error. If tools are deferred, load them and retry once before reporting a problem.

## Keeping the docs true (this is what makes new sessions consistent)
- docs/MASTER_PLAN.md is the MASTER copy of the design. The claude.ai Project doc
  `design/nearby-services-marketplace-design.md` is a COPY. Change the repo file first.
- docs/STATUS.md is the live state. At the end of every phase or work session update: "Last updated",
  current phase, what is done / not verified, next step, open decisions.
- When docs/MASTER_PLAN.md changes: tell the user to re-upload it to the claude.ai Project doc, then run
  `python3 scripts/check-docs.py --mark-synced`.
- Before every push: update the changelog in readme.txt, then run `npm run docs:check`.

@docs/STATUS.md
@docs/MASTER_PLAN.md
'''

STATUS_MD = r'''# lelelolo — live status

Last updated: 2026-12-10

Read together with docs/MASTER_PLAN.md (the full design). Update this file at the end of every
phase or work session. Build phases below (0-6) are build steps, not the marketing "Releases" in the plan.

## Current position
- Build phases 0-3 are done (see table). Next build phase: **Phase 4 — Orders, time-slot booking, price lock, chat**.
- Per working rule 14, the next step is: present the Phase 4 plan + recommendation, then WAIT for the user's approval before patching.
- Latest work (2026-12-10): session memory system (CLAUDE.md, this file, SessionStart hook, docs:check, pointer files).

## Build phases
| Phase | What | Status |
|---|---|---|
| 0 | Monorepo, design tokens, shared types and rules, slide toggle, empty apps | Done, tests pass |
| 1 | Supabase schema with row-level security, 27 security tests; PostGIS search functions (0002) | Schema done and tested; PostGIS file written but not run |
| 2 | Look Around: search, filters, live counts, sorting, clustering; Map and Grid screens (sample data) | Done; screens never run on a phone |
| 3 | Vendor app: phone-code sign-in, profile with required photo, catalog, weekly hours, online switch with approval and auto-offline | Done; screens never run on a phone; "send for approval" is local only |
| 4 | Orders, time-slot booking, price lock, chat | Not started |
| 5 | Request now, live tracking, proof of delivery | Not started |
| 6 | Website: Master admin, franchise dashboard, rewards, affiliates | Not started |

## Not yet verified
Anything on a real phone, the PostGIS functions, the real SMS provider, any connection to a live Supabase project.

## Blockers / inputs still needed from the user
Keys for the Supabase TEST project, Google Maps and the SMS provider (go in .env, never production).

## Open decisions (do not build around these until the user decides)
- Driver app: inside vendor app, standalone later, or separate from the start. Recommendation: option 2 (driver mode in vendor app first, standalone later). Nothing driver-specific is built yet.
- Repo layout: one monorepo vs one repo per app. Recommendation: keep one monorepo. Until decided: all work happens in ~/Desktop/lelelolo.

## Known gaps in the setup (checked 2026-12-10)
- No .git directory was found inside ~/Desktop/lelelolo when this memory system was installed, although GitHub is cygnusorbit/lelelolo. Confirm git is initialised and the remote is set before the first push.
- `npm run docs:check` warns until docs/MASTER_PLAN.md has been re-uploaded to the claude.ai Project doc and `python3 scripts/check-docs.py --mark-synced` has been run.

## Docs workflow
- Master copy: docs/MASTER_PLAN.md. claude.ai Project doc design/nearby-services-marketplace-design.md is a copy.
- Changelog lives in readme.txt and must be updated before every git push.
'''

CHECK_DOCS_PY = r'''#!/usr/bin/env python3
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
'''

SESSION_START_SH = r'''#!/usr/bin/env bash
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
'''

SETTINGS_ROOT = {
    "hooks": {
        "SessionStart": [
            {
                "matcher": "startup|resume|clear|compact",
                "hooks": [
                    {
                        "type": "command",
                        "command": 'bash "$CLAUDE_PROJECT_DIR/.claude/hooks/session-start.sh"',
                    }
                ],
            }
        ]
    }
}

SETTINGS_POINTER = {
    "hooks": {
        "SessionStart": [
            {
                "matcher": "startup|resume|clear|compact",
                "hooks": [
                    {
                        "type": "command",
                        "command": 'bash "$CLAUDE_PROJECT_DIR/../lelelolo/.claude/hooks/session-start.sh"',
                    }
                ],
            }
        ]
    }
}

POINTER_TEMPLATE = r'''# {name} — placeholder folder, do not build here

All lelelolo code lives in ONE monorepo: ~/Desktop/lelelolo ({where}).
Open Claude Code in ~/Desktop/lelelolo for real work. Repo layout is an open decision (MASTER_PLAN section 14);
until the user decides otherwise, do not create code in this folder.

If a session was started here by mistake: read ../lelelolo/CLAUDE.md, ../lelelolo/docs/STATUS.md and
../lelelolo/docs/MASTER_PLAN.md first, follow the rules in that CLAUDE.md, and work in ../lelelolo.

@../lelelolo/CLAUDE.md
'''

POINTER_WHERE = {
    "lelelolo-vendor": "the vendor app is apps/vendor",
    "lelelolo-customer": "the customer app is apps/customer",
    "lelelolo-driver": "there is no driver code yet; driver mode is planned inside apps/vendor, see the open driver-app decision",
}

README_OLD_DESIGN = "Design doc: Project doc design/nearby-services-marketplace-design.md\n"
README_NEW_DESIGN = (
    "Design doc: docs/MASTER_PLAN.md (master copy; the claude.ai Project doc design/nearby-services-marketplace-design.md is a synced copy)\n"
    "Live status: docs/STATUS.md. Claude Code loads CLAUDE.md + both docs automatically each session. Check with: npm run docs:check\n"
)
README_CHANGELOG = (
    "  2026-12-10  Session memory system: CLAUDE.md (rules + imports of docs/STATUS.md and docs/MASTER_PLAN.md), SessionStart hook "
    "(.claude/hooks/session-start.sh), scripts/check-docs.py (npm run docs:check), pointer CLAUDE.md files in the three placeholder folders.\n"
)

PKG_OLD = '    "build": "turbo run build"\n'
PKG_NEW = '    "build": "turbo run build",\n    "docs:check": "python3 scripts/check-docs.py"\n'

GITIGNORE_LINE = ".claude/settings.local.json"


# ---------------------------------------------------------------- planning (validate first)

def count_once(text, needle, label):
    n = text.count(needle)
    if n != 1:
        die("%s: expected target text exactly once, found %d times" % (label, n))


if not ROOT.is_dir():
    die("project root not found: %s (set LELELOLO_ROOT)" % ROOT)
if not (ROOT / "docs" / "MASTER_PLAN.md").is_file():
    die("docs/MASTER_PLAN.md is missing; it must exist before running this patch")

readme = ROOT / "readme.txt"
pkg = ROOT / "package.json"
gitignore = ROOT / ".gitignore"
for p in (readme, pkg, gitignore):
    if not p.is_file():
        die("%s not found" % p)

readme_text = readme.read_text(encoding="utf-8")
if README_NEW_DESIGN in readme_text:
    new_readme = readme_text
else:
    count_once(readme_text, README_OLD_DESIGN, "readme.txt design-doc line")
    new_readme = readme_text.replace(README_OLD_DESIGN, README_NEW_DESIGN)
if README_CHANGELOG not in new_readme:
    count_once(new_readme, "CHANGELOG\n", "readme.txt CHANGELOG heading")
    new_readme = new_readme.rstrip("\n") + "\n" + README_CHANGELOG

pkg_text = pkg.read_text(encoding="utf-8")
if '"docs:check"' in pkg_text:
    new_pkg = pkg_text
else:
    count_once(pkg_text, PKG_OLD, "package.json build script")
    new_pkg = pkg_text.replace(PKG_OLD, PKG_NEW)
try:
    json.loads(new_pkg)
except ValueError as exc:
    die("package.json would not be valid JSON after the edit: %s" % exc)

gi_text = gitignore.read_text(encoding="utf-8")
if GITIGNORE_LINE in gi_text.splitlines():
    new_gi = gi_text
else:
    new_gi = gi_text.rstrip("\n") + "\n" + GITIGNORE_LINE + "\n"

pointer_dirs = []
for name in SIBLINGS:
    d = ROOT.parent / name
    if d.is_dir():
        pointer_dirs.append(d)
    else:
        print("NOTE: %s does not exist, skipping its pointer files" % d)

# ---------------------------------------------------------------- writing

backed_up = []


def backup(path):
    rel = path.relative_to(ROOT.parent)
    dest = BACKUP_DIR / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, dest)
    backed_up.append(str(dest))


def write(path, content, create_only=False, executable=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if create_only:
            print("kept (create-only, already exists): %s" % path)
            return
        if path.read_text(encoding="utf-8") == content:
            print("unchanged: %s" % path)
            return
        backup(path)
    path.write_text(content, encoding="utf-8")
    if executable:
        path.chmod(0o755)
    print("wrote: %s" % path)


write(ROOT / "CLAUDE.md", CLAUDE_MD, create_only=True)
write(ROOT / "docs" / "STATUS.md", STATUS_MD, create_only=True)
write(ROOT / "scripts" / "check-docs.py", CHECK_DOCS_PY, executable=True)
write(ROOT / ".claude" / "hooks" / "session-start.sh", SESSION_START_SH, executable=True)
write(ROOT / ".claude" / "settings.json", json.dumps(SETTINGS_ROOT, indent=2) + "\n")
write(readme, new_readme)
write(pkg, new_pkg)
write(gitignore, new_gi)

for d in pointer_dirs:
    write(d / "CLAUDE.md", POINTER_TEMPLATE.format(name=d.name, where=POINTER_WHERE[d.name]))
    write(d / ".claude" / "settings.json", json.dumps(SETTINGS_POINTER, indent=2) + "\n")

# ---------------------------------------------------------------- self-verification

problems = []
for rel in ["CLAUDE.md", "docs/STATUS.md", "docs/MASTER_PLAN.md", "scripts/check-docs.py",
            ".claude/hooks/session-start.sh", ".claude/settings.json"]:
    if not (ROOT / rel).is_file():
        problems.append("missing after patch: " + rel)
try:
    json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    json.loads(pkg.read_text(encoding="utf-8"))
except ValueError as exc:
    problems.append("invalid JSON: %s" % exc)
for d in pointer_dirs:
    for rel in ["CLAUDE.md", ".claude/settings.json"]:
        if not (d / rel).is_file():
            problems.append("missing pointer file: %s/%s" % (d.name, rel))

if backed_up:
    print("Backups of overwritten files:")
    for b in backed_up:
        print("  " + b)
if problems:
    die("self-check failed:\n  " + "\n  ".join(problems))
print("DONE: all self-checks passed")
print("REMINDER: update the changelog in readme.txt before pushing to git.")
