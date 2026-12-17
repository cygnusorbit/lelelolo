"""Phase 29F-4: page pass. (1) Every box that starts with a plain title becomes <Card title=...> (the title moves into the card's header row, which is a
line-separated row in Sash). (2) The few places that still read fixed palette colours for page chrome now read the theme colours, so the colour
settings reach them. (3) Status words in two tables become Badges. Safe to run again: nothing matches after the first run."""
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch, ROOT

p = Patch("149_page-pass")
SRC = ROOT / "apps" / "web" / "src"
SKIP = {"components/ui.tsx", "components/Shell.tsx", "app/settings/theme/page.tsx"}

TITLE_TEXT = re.compile(r'<Card>(\s*)<H2>([^<>{}"]*)</H2>(\s*)')
TITLE_EXPR = re.compile(r'<Card>(\s*)<H2>\{(`[^`]*`|[^<>{}]*)\}</H2>(\s*)')

def drop_h2_import(text):
    if "<H2" in text:
        return text
    def fix(m):
        line = m.group(0)
        line = re.sub(r"\bH2, ", "", line, count=1) if re.search(r"\bH2, ", line) else re.sub(r", H2\b", "", line, count=1)
        return line
    return re.sub(r"import \{[^}]*\bH2\b[^}]*\} from '[^']*ui';", fix, text, count=1)

changed_cards = 0
for f in sorted(SRC.rglob("*.tsx")):
    rel = f.relative_to(SRC).as_posix()
    if rel in SKIP or rel.endswith(".test.tsx"):
        continue
    cur = p._current(f)
    new = TITLE_TEXT.sub(lambda m: f'<Card title="{m.group(2)}">{m.group(3)}', cur)
    new = TITLE_EXPR.sub(lambda m: f'<Card title={{{m.group(2)}}}>{m.group(3)}', new)
    if new != cur:
        changed_cards += len(TITLE_TEXT.findall(cur)) + len(TITLE_EXPR.findall(cur))
        new = drop_h2_import(new)
        p._set(f, new)

def edit(rel, pairs, import_line=None):
    f = SRC / rel
    if not f.exists():
        p.abort(f"{rel} not found")
    cur = p._current(f)
    new = cur
    for old, repl in pairs:
        new = new.replace(old, repl)
    if import_line and "lib/webTheme'" not in new:
        # add the import after the last existing import line
        lines = new.split("\n")
        last = max(i for i, l in enumerate(lines) if l.startswith("import "))
        lines.insert(last + 1, import_line)
        new = "\n".join(lines)
    if new != cur:
        p._set(f, new)

edit("app/a/[code]/page.tsx", [("background: colors.background,", "background: themeVar.card,")])
edit("components/Campaigns.tsx", [("${colors.border}", "${themeVar.line}"), ("<div style={{ ...textStyles.body, display: 'flex'", "<div style={{ ...textStyles.body, color: themeVar.text, display: 'flex'"),
                                  ("<label style={{ ...textStyles.body, display: 'flex'", "<label style={{ ...textStyles.body, color: themeVar.text, display: 'flex'")], "import { themeVar } from '../lib/webTheme';")
edit("components/WidgetEditor.tsx", [("background: colors.background,", "background: themeVar.card,"), ("${colors.border}", "${themeVar.line}"),
                                   ("<span style={{ ...textStyles.h3 }}>{NAMES", "<span style={{ ...textStyles.h3, color: themeVar.text }}>{NAMES"),
                                   ("<span style={{ ...textStyles.caption }}>{NAMES", "<span style={{ ...textStyles.caption, color: themeVar.muted }}>{NAMES"),
                                   ("<span aria-hidden style={{ ...textStyles.caption, width: sizes.badge", "<span aria-hidden style={{ ...textStyles.caption, color: themeVar.muted, width: sizes.badge")], "import { themeVar } from '../lib/webTheme';")
edit("components/TerritoryMap.tsx", [("border: `${sizes.borderThin}px solid ${colors.border}`", "border: `${sizes.borderThin}px solid ${themeVar.line}`")], "import { themeVar } from '../lib/webTheme';")
edit("components/BetaBanner.tsx", [("...textStyles.caption, color: colors.text,", "...textStyles.caption, color: themeVar.text,")], "import { themeVar } from '../lib/webTheme';")
edit("app/franchise/brand/page.tsx", [("<label style={{ ...textStyles.body, display: 'flex'", "<label style={{ ...textStyles.body, color: themeVar.text, display: 'flex'")], "import { themeVar } from '../../../lib/webTheme';")

def badge_import(text):
    if "Badge" in text.split("\nexport", 1)[0]:
        return text
    return re.sub(r"import \{ ([^}]*) \} from '\./ui';", lambda m: f"import {{ Badge, {m.group(1)} }} from './ui';", text, count=1)

f = SRC / "components/SosAlerts.tsx"; cur = p._current(f)
new = cur.replace("a.status === 'open' ? 'Open' : `Closed ${a.handled_at ? when(a.handled_at) : ''}`,",
                  "a.status === 'open' ? <Badge key=\"status\" tone=\"danger\">Open</Badge> : <Badge key=\"status\" tone=\"muted\">{`Closed ${a.handled_at ? when(a.handled_at) : ''}`}</Badge>,")
if new != cur: p._set(f, badge_import(new))
f = SRC / "components/VendorQueue.tsx"; cur = p._current(f)
new = cur.replace("v.online ? 'Yes' : 'No',", "<Badge key=\"online\" tone={v.online ? 'success' : 'muted'}>{v.online ? 'Yes' : 'No'}</Badge>,")
if new != cur: p._set(f, badge_import(new))

print(f"cards moved to the header row in this run: {changed_cards}")
p.apply()
