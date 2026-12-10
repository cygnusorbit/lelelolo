#!/usr/bin/env python3
"""
Patch 2026-12-10_02: add `--minor` mode to scripts/update_version.py and record the rule
"version bumps only on major pushes" in CLAUDE.md and docs/STATUS.md.

Run: python3 ~/Desktop/lelelolo/.patch-backups/2026-12-10_02_minor-mode.py
Other location: LELELOLO_ROOT=/path/to/lelelolo python3 <this file>
Every target text must be found EXACTLY ONCE or nothing is written. Files are backed up first.
Re-running after success is safe (it detects the patch is already applied).
"""
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(os.environ.get("LELELOLO_ROOT", Path.home() / "Desktop" / "lelelolo")).resolve()
BK = ROOT / ".patch-backups" / "_originals" / ("minor-mode-" + time.strftime("%Y%m%d-%H%M%S"))

SCRIPT_EDITS = [
# 1 docstring
('''    python3 scripts/update_version.py "commit message" 0.0.1 --no-push   # do everything except the push
''',
'''    python3 scripts/update_version.py "commit message" 0.0.1 --no-push   # do everything except the push
    python3 scripts/update_version.py "commit message" --minor           # SMALL change: commit + push, no version bump, no tag
                                                                         # (logged under "== Unreleased ==" in the changelog;
                                                                         #  the next major push turns that heading into the release)
'''),
# 2 flags
('''NO_PUSH = "--no-push" in raw_args
raw_args = [a for a in raw_args if a not in ("--dry-run", "--no-push")]
''',
'''NO_PUSH = "--no-push" in raw_args
MINOR = "--minor" in raw_args
raw_args = [a for a in raw_args if a not in ("--dry-run", "--no-push", "--minor")]
'''),
# 3 version selection
('''cur_t = parse_ver(current_version) or (0, 0, 0)
if requested is None:
    target_t = (cur_t[0], cur_t[1], cur_t[2] + 1)
else:
    target_t = parse_ver(requested)
''',
'''cur_t = parse_ver(current_version) or (0, 0, 0)
if MINOR:
    if requested is not None:
        die("--minor does not take a version number. Versions change only on major pushes: run without --minor.")
    target_t = cur_t
elif requested is None:
    target_t = (cur_t[0], cur_t[1], cur_t[2] + 1)
else:
    target_t = parse_ver(requested)
'''),
# 4 banner
('''print(f"=== [{PROJECT}] SYNCHRONIZING TO VERSION {target_version} (current: {current_version}) ===")
''',
'''if MINOR:
    print(f"=== [{PROJECT}] MINOR PUSH (version stays {current_version}, no tag) ===")
else:
    print(f"=== [{PROJECT}] SYNCHRONIZING TO VERSION {target_version} (current: {current_version}) ===")
'''),
# 5 version fields skipped on minor
('''for vf in version_files():
''',
'''for vf in ([] if MINOR else version_files()):
'''),
# 6 heading constants
('''HEADING_RE = re.compile(r"^\\s*==\\s*(\\d+\\.\\d+\\.\\d+)\\b.*==\\s*$")
''',
'''HEADING_RE = re.compile(r"^\\s*==\\s*(\\d+\\.\\d+\\.\\d+)\\b.*==\\s*$")
UNREL_RE = re.compile(r"^\\s*==\\s*Unreleased\\b.*==\\s*$")
ANY_HEAD_RE = re.compile(r"^\\s*==\\s*\\S.*==\\s*$")
UNRELEASED_HEAD = "  == Unreleased (goes into the next major push) =="
'''),
# 7 readme Version line untouched on minor
('''    if re.search(r"^Version:.*$", text, re.M):
        text = re.sub(r"^Version:.*$", f"Version: {target_version}", text, count=1, flags=re.M)
''',
'''    if MINOR:
        pass  # small change: the Version line stays as it is
    elif re.search(r"^Version:.*$", text, re.M):
        text = re.sub(r"^Version:.*$", f"Version: {target_version}", text, count=1, flags=re.M)
'''),
# 8 changelog logic
('''    head = f"  == {target_version} (released {today}) =="
    hidx = None
    for i in range(cl + 1, len(lines)):
        hm = HEADING_RE.match(lines[i])
        if hm and hm.group(1) == target_version:
            hidx = i
            break
    if hidx is None:
        lines[cl + 1:cl + 1] = [head, entry]
    else:
        lines[hidx] = head
        end = next((i for i in range(hidx + 1, len(lines)) if HEADING_RE.match(lines[i])), len(lines))
''',
'''    head = UNRELEASED_HEAD if MINOR else f"  == {target_version} (released {today}) =="
    hidx = None
    unrel = None
    for i in range(cl + 1, len(lines)):
        if UNREL_RE.match(lines[i]) and unrel is None:
            unrel = i
            if MINOR:
                hidx = i
                break
        hm = HEADING_RE.match(lines[i])
        if not MINOR and hm and hm.group(1) == target_version:
            hidx = i
            break
    if hidx is None and not MINOR and unrel is not None:
        hidx = unrel  # entries logged as Unreleased become this release
    if hidx is None:
        lines[cl + 1:cl + 1] = [head, entry]
    else:
        lines[hidx] = head
        end = next((i for i in range(hidx + 1, len(lines)) if ANY_HEAD_RE.match(lines[i])), len(lines))
'''),
# 9 STATUS current version untouched on minor
('''        if re.search(r"^Current version:.*$", text, re.M):
            text = re.sub(r"^Current version:.*$", f"Current version: {target_version}", text, count=1, flags=re.M)
''',
'''        if MINOR:
            pass  # small change: Current version stays as it is
        elif re.search(r"^Current version:.*$", text, re.M):
            text = re.sub(r"^Current version:.*$", f"Current version: {target_version}", text, count=1, flags=re.M)
'''),
# 10 dry-run message
('''    print(f"\\n[DRY RUN] would commit '{commit_msg}', tag {tag_name}, branch {branch_backup}, then push origin {BRANCH}.")
''',
'''    if MINOR:
        print(f"\\n[DRY RUN] would commit '{commit_msg}' and push origin {BRANCH} (no version bump, no tag).")
    else:
        print(f"\\n[DRY RUN] would commit '{commit_msg}', tag {tag_name}, branch {branch_backup}, then push origin {BRANCH}.")
'''),
# 11 tag + backup branch only on major
('''run_git(["tag", "-a", "-f", tag_name, "-m", f"{PROJECT.lower()} {target_version}: {commit_msg}"])
print(f"[OK] git tag -a {tag_name}")

run_git(["branch", "-f", branch_backup])
print(f"[OK] git branch {branch_backup}")
''',
'''if not MINOR:
    run_git(["tag", "-a", "-f", tag_name, "-m", f"{PROJECT.lower()} {target_version}: {commit_msg}"])
    print(f"[OK] git tag -a {tag_name}")

    run_git(["branch", "-f", branch_backup])
    print(f"[OK] git branch {branch_backup}")
'''),
# 12 tag push only on major
('''tag_res = run_git(["push", "origin", f"+refs/tags/{tag_name}"], allow_fail=True)
if tag_res.returncode == 0:
    print(f"[OK] pushed tag {tag_name}")
else:
    print(f"[WARNING] tag {tag_name} was not pushed:\\n{tag_res.stderr.strip()}")
''',
'''if not MINOR:
    tag_res = run_git(["push", "origin", f"+refs/tags/{tag_name}"], allow_fail=True)
    if tag_res.returncode == 0:
        print(f"[OK] pushed tag {tag_name}")
    else:
        print(f"[WARNING] tag {tag_name} was not pushed:\\n{tag_res.stderr.strip()}")
'''),
# 13 final message
('''print(f"\\n[COMPLETE] Version {target_version} updated, committed as '{commit_msg}', and pushed.")
''',
'''if MINOR:
    print(f"\\n[COMPLETE] Minor change committed as '{commit_msg}' and pushed (version stays {current_version}).")
else:
    print(f"\\n[COMPLETE] Version {target_version} updated, committed as '{commit_msg}', and pushed.")
'''),
]

CLAUDE_EDITS = [
('''- Commands: npm install · npm run typecheck · npm test · npm run docs:check
''',
'''- Commands: npm install · npm run typecheck · npm test · npm run docs:check
- Release: MAJOR push = `python3 scripts/update_version.py "message" X.Y.Z` (bumps every version, tags, pushes).
  SMALL change = `python3 scripts/update_version.py "message" --minor` (commit + push, no version bump, no tag).
  Add `--dry-run` to preview. Run these in the user's own Terminal (a cloud session cannot push to GitHub).
'''),
('''Bump the heading and every package.json/app.json version together, only when the user says a release push is happening.
''',
'''Versions change ONLY on major pushes (the user decides which push is major); small changes use `--minor` and are logged under "== Unreleased ==" in the changelog. Never bump versions on your own.
'''),
]

STATUS_EDITS = [
('''Versions: 0.0.1 = the next push (already set in all package.json/app.json); all earlier work is 0.0.0.
''',
'''Version 0.0.1 was released on 2026-12-10 (all earlier work is 0.0.0). Versions change ONLY on major pushes: `python3 scripts/update_version.py "message" X.Y.Z`. Small changes: `python3 scripts/update_version.py "message" --minor` (no bump, no tag; logged under "== Unreleased ==" until the next major push).
'''),
]


def die(msg):
    print("ABORT: " + msg)
    sys.exit(1)


def plan(rel, edits):
    path = ROOT / rel
    if not path.is_file():
        die(f"{rel} not found under {ROOT}")
    text = path.read_text(encoding="utf-8")
    pending = []
    for old, new in edits:
        if new in text:
            continue  # already applied
        n = text.count(old)
        if n != 1:
            die(f"{rel}: target text found {n} times (need exactly 1):\n---\n{old[:200]}\n---")
        pending.append((old, new))
    return path, text, pending


plans = [plan("scripts/update_version.py", SCRIPT_EDITS), plan("CLAUDE.md", CLAUDE_EDITS), plan("docs/STATUS.md", STATUS_EDITS)]

if not any(p[2] for p in plans):
    print("Nothing to do: patch already applied.")
    sys.exit(0)

BK.mkdir(parents=True, exist_ok=True)
for path, text, pending in plans:
    if not pending:
        print(f"unchanged: {path.relative_to(ROOT)}")
        continue
    shutil.copy2(path, BK / path.name)
    for old, new in pending:
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")
    print(f"patched ({len(pending)} edits): {path.relative_to(ROOT)}")

import ast
ast.parse((ROOT / "scripts" / "update_version.py").read_text(encoding="utf-8"))
print("DONE: update_version.py still parses. Backups in", BK)
print("REMINDER: update the changelog in readme.txt before pushing (the script does it for you).")
