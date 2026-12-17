"""Phase 29F-4 (second sweep): card titles that mix text and values, like <H2>Colours: {scopeLabel}</H2>, also move into the card header row
(they become title={`Colours: ${scopeLabel}`}). Same rules as patch 149. Safe to run again."""
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch, ROOT

p = Patch("150_page-pass-mixed-titles")
SRC = ROOT / "apps" / "web" / "src"
SKIP = {"components/ui.tsx", "components/Shell.tsx", "app/settings/theme/page.tsx"}
MIXED = re.compile(r'<Card>(\s*)<H2>([^<>`]*\{[^<>{}`]*\}[^<>`]*)</H2>(\s*)')

def title_of(text):
    return "{`" + re.sub(r"\{([^{}]*)\}", r"${\1}", text) + "`}"

def drop_h2_import(text):
    if "<H2" in text:
        return text
    def fix(m):
        line = m.group(0)
        return re.sub(r"\bH2, ", "", line, count=1) if re.search(r"\bH2, ", line) else re.sub(r", H2\b", "", line, count=1)
    return re.sub(r"import \{[^}]*\bH2\b[^}]*\} from '[^']*ui';", fix, text, count=1)

n = 0
for f in sorted(SRC.rglob("*.tsx")):
    rel = f.relative_to(SRC).as_posix()
    if rel in SKIP:
        continue
    cur = p._current(f)
    new = MIXED.sub(lambda m: f"<Card title={title_of(m.group(2))}>{m.group(3)}", cur)
    if new != cur:
        n += len(MIXED.findall(cur))
        p._set(f, drop_h2_import(new))
print(f"mixed titles moved in this run: {n}")
p.apply()
