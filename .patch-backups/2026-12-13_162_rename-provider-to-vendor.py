"""Phase 31 / parts 3-4: "Provider" becomes "Vendor" (the role name in docs/MASTER_PLAN.md section 3) in visible text, menus and comments.
It uses the rules in scripts/names_rules.py, so lines where "provider" means something else (React or sign-in providers, SMS provider, third-party
service providers, database columns and the database's own error texts) are left alone. Thai text (th.ts) is not touched: the plan gives no Thai
word for Vendor. Tests and migrations are not touched. Re-run safe."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from _patchlib import Patch, ROOT
from names_rules import files, fix_line, skipped, TOKEN

p = Patch("162_rename-provider-to-vendor")
changed_files = changed_lines = 0
left = []
for f in files():
    old = f.read_text(encoding="utf-8")
    lines = old.splitlines(keepends=True)
    new_lines = [fix_line(x) for x in lines]
    for n, x in enumerate(lines, 1):
        if skipped(x) and TOKEN.search(x):
            left.append(f"{f.relative_to(ROOT).as_posix()}:{n}: {x.strip()[:150]}")
    new = "".join(new_lines)
    if new != old:
        changed_files += 1
        changed_lines += sum(1 for a, b in zip(lines, new_lines) if a != b)
        p._set(f, new)
print(f"Will change {changed_lines} lines in {changed_files} files.")
print(f"Left on purpose ({len(left)} lines where 'provider' means something else):")
for x in left:
    print("  " + x)
p.apply()
