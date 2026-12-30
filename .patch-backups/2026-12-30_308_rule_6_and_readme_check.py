"""Patch 308 - CLAUDE.md rule 6 (check all of readme.txt before a push) and rule 25 (as in the Project instructions); npm run docs:check compares readme.txt with the code.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-30_308_rule_6_and_readme_check.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('308_rule_6_and_readme_check')
p.replace_once('CLAUDE.md', ' Never bump versions on your own.\n', ' Never bump versions on your own. Before every push, also check the part of readme.txt above the changelog (LAYOUT, SETUP, TRYING IT) and correct anything that no longer matches the code.\n')
R24 = '24. End every reply with a third list, "Names used", giving each name with its plan line, next to "Verified" and "Not verified / risks".\n'
p.replace_once('CLAUDE.md', R24, R24 + '25. Every shell command, patch run and test run given to the user starts with the project root, so it works from any folder: `cd ~/Desktop/lelelolo && <command>`. Patch runs look like `cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/<file>.py`. In your own tool calls also start with the root folder (`cd $HOME/mnt/lelelolo && ...`). Never assume the current folder.\n')
p.replace_once('scripts/check-docs.py', '''def main(argv):
''', '''def check_readme():
    """The part of readme.txt above the changelog must match the code: the version, the last migration, the Edge Functions, the apps and packages."""
    top = README.read_text(encoding="utf-8").split("\\nCHANGELOG", 1)[0]
    problems = []

    version = json.loads((ROOT / "package.json").read_text(encoding="utf-8")).get("version")
    m = re.search(r"^Version:\\s*(\\S+)", top, re.M)
    if not m or m.group(1) != version:
        problems.append("Version is " + (m.group(1) if m else "missing") + ", package.json says " + str(version))

    last = max((f.name[:4] for f in (ROOT / "supabase" / "migrations").glob("[0-9][0-9][0-9][0-9]_*.sql")), default=None)
    named = re.findall(r"0001 to (\\d{4})", top)
    if last and (not named or any(n != last for n in named)):
        problems.append("migrations are written as 0001 to " + (", ".join(sorted(set(named))) or "nothing") + ", the last file is " + last)

    folder = ROOT / "supabase" / "functions"
    real = {d.name for d in folder.iterdir() if d.is_dir() and not d.name.startswith(("_", "."))} if folder.is_dir() else set()
    m = re.search(r"Edge Functions \\(([^)]*)\\)", top)
    listed = {n.strip() for n in m.group(1).split(",") if n.strip()} if m else set()
    if real - listed:
        problems.append("Edge Functions not listed: " + ", ".join(sorted(real - listed)))
    if listed - real:
        problems.append("Edge Functions listed but gone: " + ", ".join(sorted(listed - real)))

    for kind in ("apps", "packages"):
        for pkg in sorted((ROOT / kind).glob("*/package.json")):
            rel = kind + "/" + pkg.parent.name
            if not re.search(r"^\\s+" + re.escape(rel) + r"\\s", top, re.M):
                problems.append("LAYOUT has no line for " + rel)

    for text in problems:
        add("FAIL", "readme.txt (above the changelog) is out of date: " + text)
    if not problems:
        add("OK", "readme.txt (above the changelog) matches the version, migrations, Edge Functions, apps and packages")


def main(argv):
''')
p.replace_once('scripts/check-docs.py', '    if PLAN.is_file():\n        if not SYNC_MARK.is_file():', '    if README.is_file():\n        check_readme()\n\n    if PLAN.is_file():\n        if not SYNC_MARK.is_file():')
p.replace_once('readme.txt', '  == 0.0.14 (released 2026-12-30) ==\n', '  == 0.0.14 (released 2026-12-30) ==\n  2026-12-30  readme.txt above the changelog is current again (patch 307), and npm run docs:check now stops a push when its version, migrations, Edge Functions, apps or packages do not match the code; CLAUDE.md rule 6 extended, rule 25 added (patch 308).\n')
p.apply()
