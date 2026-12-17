#!/usr/bin/env python3
"""Names check (CLAUDE.md rules 19-24). Part of `npm run docs:check`; run alone with `npm run names:check`.

1. "Provider" must not be used as the role name (the plan says Vendor), see scripts/names_rules.py.
2. Every page that the Names table in docs/MASTER_PLAN.md lists under "Pages named after the role" must have a link with exactly that label
   in the website menu (apps/web/src/lib/nav.ts). A named page with no link is a GAP.
Exit code 1 when a FAIL is found.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from names_rules import ROOT, violations  # noqa: E402

PLAN = ROOT / "docs" / "MASTER_PLAN.md"
NAV = ROOT / "apps" / "web" / "src" / "lib" / "nav.ts"


def run():
    results = []
    bad = violations()
    if bad:
        for path, n, text in bad[:25]:
            results.append(("FAIL", f"names: {path}:{n} uses 'Provider' as the role name (use Vendor): {text[:110]}"))
        if len(bad) > 25:
            results.append(("FAIL", f"names: {len(bad) - 25} more lines like that (run: python3 scripts/check_names.py)"))
    else:
        results.append(("OK", "names: no 'Provider' used as the role name"))

    if not PLAN.is_file() or not NAV.is_file():
        results.append(("FAIL", "names: docs/MASTER_PLAN.md or apps/web/src/lib/nav.ts is missing"))
        return results
    m = re.search(r"\*\*Pages named after the role[^\n]*?\*\*\s*([^\n]+?)\.\s*$", PLAN.read_text(encoding="utf-8"), re.M)
    if not m:
        results.append(("FAIL", "names: docs/MASTER_PLAN.md has no 'Pages named after the role' line in the Names table"))
        return results
    nav = NAV.read_text(encoding="utf-8")
    for name in [x.strip() for x in m.group(1).split(",") if x.strip()]:
        if re.search(r"label: '" + re.escape(name) + r"'", nav):
            results.append(("OK", f"names: the website menu has a '{name}' page"))
        else:
            results.append(("FAIL", f"names: the plan names a '{name}' page but the website menu has no link labelled '{name}' (GAP)"))
    return results


if __name__ == "__main__":
    out = run()
    for level, msg in out:
        print("[names-check] " + level + ": " + msg)
    sys.exit(1 if any(level == "FAIL" for level, _ in out) else 0)
