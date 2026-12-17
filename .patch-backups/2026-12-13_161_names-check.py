"""Phase 31 / part 2: the names check. scripts/names_rules.py holds the rules (shared with the rename patch), scripts/check_names.py runs them,
and `npm run docs:check` now includes it. It fails when "Provider" is used as the role name in visible text or comments, and when a page that
the plan's Names table names has no link in the website menu."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

RULES = r'''"""Naming rules for lelelolo, shared by scripts/check_names.py and the rename patch.

The role is called Vendor (docs/MASTER_PLAN.md, section 3 and the Names table). "Provider" is not the role name.
A line is left alone when "provider" there means something else: a React or sign-in provider, an SMS provider, third-party service
providers, a database column or an error text that the database itself produces. Those rules are listed in SKIP_LINE.
"""
import os
import re
from pathlib import Path

ROOT = Path(os.environ.get("LELELOLO_ROOT") or Path(__file__).resolve().parent.parent).resolve()

SCAN = [
    "apps/web/src", "apps/customer/app", "apps/customer/src", "apps/vendor/app", "apps/vendor/src",
    "packages/ui/src", "packages/types/src", "packages/supabase/src", "packages/discovery/src", "packages/vendor-core/src",
    "packages/i18n/src", "packages/tokens/src", "supabase/functions",
    "apps/customer/app.json", "apps/vendor/app.json", "docs/STATUS.md",
]
SUFFIXES = {".ts", ".tsx", ".json", ".md"}
EXCLUDE = ("/node_modules/", "/.next/", "/ios/", "/android/", "/dist/", "ionicons.generated", "messages/th.ts", ".test.")

SKIP_LINE = [re.compile(p) for p in (
    r"[A-Za-z]Provider\b", r"\bProvider[A-Z]\w*", r"\.Provider\b", r"<Provider\b",
    r"sign-in provider", r"language provider", r"service providers to run the platform", r"Works without a provider", r"\bown provider\b", r"inside the provider so",
    r"\b(SMS|real SMS|identity|KYC) provider",
    r"kind: z\.enum\(\['provider'",
    r"/i, 'err\.", r"only providers have a plan", r"\bproviders:\s*(z\.|[sr]\.|number)",
)]
TOKEN = re.compile(r"(?<![\w.{$])(Provider|provider)(s?)(?![\w}])")


def files():
    for entry in SCAN:
        base = ROOT / entry
        found = [base] if base.is_file() else sorted(base.rglob("*")) if base.is_dir() else []
        for f in found:
            posix = "/" + f.relative_to(ROOT).as_posix()
            if f.is_file() and f.suffix in SUFFIXES and not any(x in posix for x in EXCLUDE):
                yield f


def skipped(line):
    return any(r.search(line) for r in SKIP_LINE)


def fix_line(line):
    if skipped(line):
        return line
    return TOKEN.sub(lambda m: ("Vendor" if m.group(1)[0] == "P" else "vendor") + m.group(2), line)


def violations():
    """(path, line number, text) for every line that still uses Provider as the role name."""
    out = []
    for f in files():
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if not skipped(line) and TOKEN.search(line):
                out.append((f.relative_to(ROOT).as_posix(), n, line.strip()))
    return out
'''

CHECK = r'''#!/usr/bin/env python3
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
'''

p = Patch("161_names-check")
p.create("scripts/names_rules.py", RULES)
p.create("scripts/check_names.py", CHECK)
p.replace_once("scripts/check-docs.py", "    failed = False\n    for level, msg in results:",
    "    sys.path.insert(0, str(Path(__file__).resolve().parent))\n    from check_names import run as run_names\n    for level, msg in run_names():\n        add(level, msg)\n\n    failed = False\n    for level, msg in results:",
    done_if="from check_names import run as run_names")
p.replace_once("package.json", '    "docs:check": "python3 scripts/check-docs.py",', '    "docs:check": "python3 scripts/check-docs.py",\n    "names:check": "python3 scripts/check_names.py",', done_if='"names:check"')
p.apply()
