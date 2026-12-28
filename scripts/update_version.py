#!/usr/bin/env python3
"""
lelelolo release script: sync the version everywhere, update the changelog,
commit, tag and push.

Usage (run from anywhere; always run it inside ~/Desktop/lelelolo):
    python3 scripts/update_version.py "commit message" 0.0.1
    python3 scripts/update_version.py "commit message"            # bumps the patch number
    python3 scripts/update_version.py "commit message" 0.0.1 --dry-run   # show what would change, write nothing
    python3 scripts/update_version.py "commit message" 0.0.1 --no-push   # do everything except the push
    python3 scripts/update_version.py "commit message" --minor           # SMALL change: commit + push, no version bump, no tag
                                                                         # (logged under "== Unreleased ==" in the changelog;
                                                                         #  the next major push turns that heading into the release)

Version rule: plain semver X.Y.Z with no leading zeros (0.0.01 is written as 0.0.1).
Everything before the first release push is 0.0.0; the next push is 0.0.1.

What it changes:
    package.json (root), apps/*/package.json, packages/*/package.json  -> "version"
    apps/*/app.json                                                    -> expo.version
    readme.txt   -> "Version:" line + CHANGELOG entry under the matching "== X.Y.Z ==" heading
    docs/STATUS.md -> "Last updated:" and "Current version:" lines
Then: docs check -> git add -A -> commit -> annotated tag working-stable-vX.Y.Z
      -> branch backup/working-stable-vX.Y.Z -> push (no force).
It stops with a clear message on any error and never prints COMPLETE unless the push worked.
"""
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

PROJECT = "LELELOLO"
REMOTE_URL = "https://github.com/cygnusorbit/lelelolo.git"
BRANCH = "main"
DEFAULT_MSG = "lelelolo update"

UPDATED = []   # files whose content changed
DRY = False


def die(msg, code=1):
    print(f"[ERROR] {msg}")
    sys.exit(code)


# ----------------------------------------------------------------------
# 1. PARSE ARGUMENTS
# ----------------------------------------------------------------------
raw_args = sys.argv[1:]
DRY = "--dry-run" in raw_args
NO_PUSH = "--no-push" in raw_args
MINOR = "--minor" in raw_args
raw_args = [a for a in raw_args if a not in ("--dry-run", "--no-push", "--minor")]

# Strip straight and curly quotes: a message typed with curly quotes reaches the
# script as several words ("lelelolo is Born") and is re-joined below.
args = [a.strip().strip("“”‘’\"'") for a in raw_args if a.strip()]
VERSION_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")

version_idx = next((i for i in range(len(args) - 1, -1, -1) if VERSION_RE.match(args[i])), None)
requested = None
if version_idx is not None:
    requested = args.pop(version_idx)
commit_msg = " ".join(args).strip() or DEFAULT_MSG

repo_dir = Path(__file__).resolve().parent.parent
root_pkg = repo_dir / "package.json"
if not root_pkg.is_file():
    die(f"package.json not found in {repo_dir}. Run this script from the lelelolo repo (scripts/update_version.py).")
try:
    root_data = json.loads(root_pkg.read_text(encoding="utf-8"))
except ValueError as exc:
    die(f"package.json is not valid JSON: {exc}")
if root_data.get("name") != "lelelolo":
    die(f"{repo_dir} does not look like the lelelolo repo (package.json name is {root_data.get('name')!r}).")
current_version = str(root_data.get("version", "0.0.0"))


def parse_ver(text):
    m = VERSION_RE.match(text)
    return tuple(int(x) for x in m.groups()) if m else None


cur_t = parse_ver(current_version) or (0, 0, 0)
if MINOR:
    if requested is not None:
        die("--minor does not take a version number. Versions change only on major pushes: run without --minor.")
    target_t = cur_t
elif requested is None:
    target_t = (cur_t[0], cur_t[1], cur_t[2] + 1)
else:
    target_t = parse_ver(requested)
target_version = ".".join(str(x) for x in target_t)
if requested is not None and requested.lstrip("v") != target_version:
    print(f"[NOTE] '{requested}' is not valid semver (leading zero); using {target_version}")
if target_t < cur_t:
    die(f"Target version {target_version} is lower than the current version {current_version}. Refusing to go backwards.")

tag_name = f"working-stable-v{target_version}"
branch_backup = f"backup/{tag_name}"
today = datetime.date.today().isoformat()

if MINOR:
    print(f"=== [{PROJECT}] MINOR PUSH (version stays {current_version}, no tag) ===")
else:
    print(f"=== [{PROJECT}] SYNCHRONIZING TO VERSION {target_version} (current: {current_version}) ===")
print(f"=== [{PROJECT}] COMMIT MESSAGE: '{commit_msg}' ===")
if DRY:
    print("=== DRY RUN: nothing will be written and git will not be touched ===")


# ----------------------------------------------------------------------
# 2. FILE HELPERS
# ----------------------------------------------------------------------
def write_if_changed(path, new_text, label):
    old_text = path.read_text(encoding="utf-8")
    if new_text == old_text:
        print(f"[OK] {label} already up to date")
        return
    if not DRY:
        path.write_text(new_text, encoding="utf-8")
    UPDATED.append(label)
    print(f"[{'WOULD UPDATE' if DRY else 'UPDATED'}] {label}")


# ----------------------------------------------------------------------
# 3. VERSION FIELDS (package.json x all workspaces, app.json x apps)
# ----------------------------------------------------------------------
def version_files():
    files = [repo_dir / "package.json"]
    for pattern in ("apps/*/package.json", "packages/*/package.json", "apps/*/app.json"):
        files += sorted(repo_dir.glob(pattern))
    return [f for f in files if "node_modules" not in f.parts]


def current_of(path, data):
    if path.name == "app.json":
        return (data.get("expo") or {}).get("version")
    return data.get("version")


VERSION_KEY_RE = re.compile(r'("version"\s*:\s*")([^"]*)(")')

for vf in ([] if MINOR else version_files()):
    rel = vf.relative_to(repo_dir).as_posix()
    text = vf.read_text(encoding="utf-8")
    try:
        data = json.loads(text)
    except ValueError as exc:
        die(f"{rel} is not valid JSON: {exc}")
    old = current_of(vf, data)
    if old is None:
        print(f"[SKIP] {rel} has no version field")
        continue
    m = VERSION_KEY_RE.search(text)
    if not m or m.group(2) != old:
        die(f'{rel}: could not find the "version": "{old}" line to edit safely. Fix it by hand and re-run.')
    new_text = text[:m.start(2)] + target_version + text[m.end(2):]
    try:
        check = json.loads(new_text)
    except ValueError as exc:
        die(f"{rel} would become invalid JSON: {exc}")
    if current_of(vf, check) != target_version:
        die(f"{rel}: version did not change as expected")
    write_if_changed(vf, new_text, rel)


# ----------------------------------------------------------------------
# 4. readme.txt: Version line + CHANGELOG entry
# ----------------------------------------------------------------------
HEADING_RE = re.compile(r"^\s*==\s*(\d+\.\d+\.\d+)\b.*==\s*$")
UNREL_RE = re.compile(r"^\s*==\s*Unreleased\b.*==\s*$")
ANY_HEAD_RE = re.compile(r"^\s*==\s*\S.*==\s*$")
UNRELEASED_HEAD = "  == Unreleased (goes into the next major push) =="
readme = repo_dir / "readme.txt"
if readme.is_file():
    text = readme.read_text(encoding="utf-8")
    if MINOR:
        pass  # small change: the Version line stays as it is
    elif re.search(r"^Version:.*$", text, re.M):
        text = re.sub(r"^Version:.*$", f"Version: {target_version}", text, count=1, flags=re.M)
    else:
        text = re.sub(r"^(=+)\n", rf"\1\nVersion: {target_version}\n", text, count=1, flags=re.M)

    lines = text.split("\n")
    if "CHANGELOG" not in lines:
        die("readme.txt has no CHANGELOG line; add one before running this script.")
    cl = lines.index("CHANGELOG")
    entry = f"  {today}  {commit_msg}"
    head = UNRELEASED_HEAD if MINOR else f"  == {target_version} (released {today}) =="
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
        section = [l.strip() for l in lines[hidx + 1:end]]
        # A section that already has an entry dated today was written by hand: do not add the commit message as a second line about the same work.
        logged_today = any(l.startswith(f"{today}  ") for l in section)
        if commit_msg not in " ".join(section) and not logged_today:
            last = end
            while last > hidx + 1 and not lines[last - 1].strip():
                last -= 1
            lines.insert(last, entry)
    write_if_changed(readme, "\n".join(lines), "readme.txt")
else:
    print("[WARNING] readme.txt not found, skipping.")


# ----------------------------------------------------------------------
# 5. docs/STATUS.md: keep the live status honest
# ----------------------------------------------------------------------
status = repo_dir / "docs" / "STATUS.md"
if status.is_file():
    text = status.read_text(encoding="utf-8")
    if re.search(r"^Last updated:.*$", text, re.M):
        text = re.sub(r"^Last updated:.*$", f"Last updated: {today}", text, count=1, flags=re.M)
        if MINOR:
            pass  # small change: Current version stays as it is
        elif re.search(r"^Current version:.*$", text, re.M):
            text = re.sub(r"^Current version:.*$", f"Current version: {target_version}", text, count=1, flags=re.M)
        else:
            text = re.sub(r"^(Last updated:.*)$", rf"\1\nCurrent version: {target_version}", text, count=1, flags=re.M)
        write_if_changed(status, text, "docs/STATUS.md")
    else:
        print("[WARNING] docs/STATUS.md has no 'Last updated:' line, left unchanged.")
else:
    print("[WARNING] docs/STATUS.md not found, skipping.")


# ----------------------------------------------------------------------
# 6. GIT HELPERS
# ----------------------------------------------------------------------
def strip_git(url):
    url = url.strip().rstrip("/").lower()
    return url[:-4] if url.endswith(".git") else url


def run_git(cmd_args, allow_fail=False):
    res = subprocess.run(["git"] + cmd_args, cwd=repo_dir, capture_output=True, text=True)
    if res.returncode != 0 and not allow_fail:
        die(f"git {' '.join(cmd_args)} failed:\n{res.stderr.strip() or res.stdout.strip()}")
    return res


# ----------------------------------------------------------------------
# 7. DOCS CHECK (fails the release on FAIL, shows WARN lines)
# ----------------------------------------------------------------------
checker = repo_dir / "scripts" / "check-docs.py"
if checker.is_file():
    print(f"\n=== [{PROJECT}] DOCS CHECK ===")
    chk = subprocess.run([sys.executable, "-I", str(checker), "--quiet"], cwd=repo_dir, capture_output=True, text=True)
    print((chk.stdout or "").strip() or "[docs-check] OK")
    if chk.returncode != 0:
        die("docs check reported FAIL lines above. Fix them, then re-run.")

if DRY:
    if MINOR:
        print(f"\n[DRY RUN] would commit '{commit_msg}' and push origin {BRANCH} (no version bump, no tag).")
    else:
        print(f"\n[DRY RUN] would commit '{commit_msg}', tag {tag_name}, branch {branch_backup}, then push origin {BRANCH}.")
    print(f"[SUMMARY] files that would change: {len(UPDATED)} ({', '.join(UPDATED) or 'none'})")
    sys.exit(0)

# ----------------------------------------------------------------------
# 8. GIT PIPELINE
# ----------------------------------------------------------------------
print(f"\n=== [{PROJECT}] RUNNING REPOSITORY PIPELINE ===")

if not (repo_dir / ".git").exists():
    run_git(["init", "-b", BRANCH])
    print(f"[OK] git init -b {BRANCH}")

remotes = run_git(["remote"], allow_fail=True).stdout.split()
if "origin" not in remotes:
    run_git(["remote", "add", "origin", REMOTE_URL])
    print(f"[OK] Added origin -> {REMOTE_URL}")
else:
    url = run_git(["remote", "get-url", "origin"], allow_fail=True).stdout.strip()
    if strip_git(url) != strip_git(REMOTE_URL):
        print(f"[WARNING] origin is {url}, expected {REMOTE_URL}. Left unchanged.")

branch = run_git(["symbolic-ref", "--short", "HEAD"], allow_fail=True).stdout.strip()
if branch and branch != BRANCH:
    die(f"You are on branch '{branch}', not '{BRANCH}'. Switch with: git switch {BRANCH}")

run_git(["add", "-A"])
print("[OK] git add -A")

staged_lines = [l for l in run_git(["diff", "--cached", "--name-status"], allow_fail=True).stdout.splitlines() if l.strip()]
SECRET_RE = re.compile(r"(^|/)(\.env(\.(local|production|development|test|staging))?|.*\.pem|.*\.p12|.*\.keystore)$|(^|/)node_modules/")
blocked = [l.split("\t")[-1] for l in staged_lines if SECRET_RE.search(l.split("\t")[-1])]
if blocked:
    run_git(["reset", "-q"], allow_fail=True)
    die("Refusing to commit secret or generated files (unstaged them again):\n  " + "\n  ".join(blocked)
        + "\nAdd them to .gitignore and re-run.")

kind_count = {"M": 0, "A": 0, "D": 0, "R": 0}
for l in staged_lines:
    if l[0] in kind_count:
        kind_count[l[0]] += 1
total_changed = len(staged_lines)
print(f"[FILES] {total_changed} changed (modified {kind_count['M']}, added {kind_count['A']}, "
      f"deleted {kind_count['D']}, renamed {kind_count['R']})")
for l in staged_lines:
    print("   " + l.replace("\t", "  "))

commit_res = run_git(["commit", "-m", commit_msg], allow_fail=True)
if commit_res.returncode == 0:
    print(f"[OK] git commit -m '{commit_msg}'")
elif "nothing to commit" in (commit_res.stdout + commit_res.stderr):
    print(f"[INFO] Working tree clean; commit '{commit_msg}' skipped.")
else:
    die("git commit failed (is git user.name / user.email set?):\n"
        + (commit_res.stderr.strip() or commit_res.stdout.strip()))

if not MINOR:
    run_git(["tag", "-a", "-f", tag_name, "-m", f"{PROJECT.lower()} {target_version}: {commit_msg}"])
    print(f"[OK] git tag -a {tag_name}")

    run_git(["branch", "-f", branch_backup])
    print(f"[OK] git branch {branch_backup}")

if NO_PUSH:
    print(f"\n[STOPPED] --no-push given. Commit and tag are local. Push later with: git push -u origin {BRANCH}")
    sys.exit(0)

print(f"[PUSHING] git push -u origin {BRANCH} ...")
push_res = run_git(["push", "-u", "origin", BRANCH], allow_fail=True)
if push_res.returncode != 0:
    out = (push_res.stdout + "\n" + push_res.stderr).strip()
    print(f"[PUSH FAILED]\n{out}")
    if "non-fast-forward" in out or "rejected" in out or "fetch first" in out:
        print("Hint: the remote has commits you do not have. Run: git pull --rebase origin main   then run this script again.")
    print("The commit and tag are saved locally. After fixing the problem, run this script again with the same arguments.")
    sys.exit(2)
print(f"[SUCCESS] Pushed to origin/{BRANCH}.")

if not MINOR:
    tag_res = run_git(["push", "origin", f"+refs/tags/{tag_name}"], allow_fail=True)
    if tag_res.returncode == 0:
        print(f"[OK] pushed tag {tag_name}")
    else:
        print(f"[WARNING] tag {tag_name} was not pushed:\n{tag_res.stderr.strip()}")

print(f"[SUMMARY] files updated: {len(UPDATED)} ({', '.join(UPDATED) or 'none'}) | files changed in commit: {total_changed}")
if MINOR:
    print(f"\n[COMPLETE] Minor change committed as '{commit_msg}' and pushed (version stays {current_version}).")
else:
    print(f"\n[COMPLETE] Version {target_version} updated, committed as '{commit_msg}', and pushed.")
