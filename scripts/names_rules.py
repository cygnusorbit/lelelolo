"""Naming rules for lelelolo, shared by scripts/check_names.py and the rename patch.

The role is called Vendor (docs/MASTER_PLAN.md, section 3 and the Names table). "Provider" is not the role name.
A line is left alone when "provider" there means something else: a React or sign-in provider, an SMS provider, third-party service
providers, a database column or an error text that the database itself produces. Those rules are listed in SKIP_LINE.
"""
import os
import re
from pathlib import Path

ROOT = Path(os.environ.get("LELELOLO_ROOT") or Path(__file__).resolve().parent.parent).resolve()

SCAN = [
    "apps/web/src", "apps/customer/app", "apps/customer/src", "apps/vendor/app", "apps/vendor/src", "apps/store/app", "apps/store/src", "apps/driver/app", "apps/driver/src",
    "packages/ui/src", "packages/types/src", "packages/supabase/src", "packages/discovery/src", "packages/vendor-core/src",
    "packages/i18n/src", "packages/tokens/src", "supabase/functions",
    "apps/customer/app.json", "apps/vendor/app.json", "apps/store/app.json", "apps/driver/app.json", "docs/STATUS.md",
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
