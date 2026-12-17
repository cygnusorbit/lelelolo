"""Docs only. Phase 1 of the Grab audit: (a) add the names approved on 2026-12-16 ("use your proposals") to the MASTER_PLAN Names table,
(b) replace the word "provider" with "Vendor" in the plan notes and the unreleased changelog entries (rule 19), (c) record it in STATUS and the changelog.
Left alone on purpose: the open decision about the vendor tab list (Interface rule), outside services ("SMS provider", "KYC provider"), code names such as AutoTranslateProvider,
and entries of released versions."""
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch, ROOT

p = Patch("181_names-vendor-wording")

WORD = re.compile(r"(?<![A-Za-z])(?<!SMS )(?<!KYC )([Pp])rovider(s?)(?![A-Za-z])")
def vendorize(text):
    return WORD.subn(lambda m: ("V" if m.group(1) == "P" else "v") + "endor" + m.group(2), text)

# (a) names table
new_rows = (
    "| **Language**, **App language** | Both apps: the Account tab entry and its page; the row on that page that opens the phone's own settings for the app | Interface rule (\"The Account tab follows Grab too\"); proposed 2026-12-15 (Grab audit), approved 2026-12-16 (\"use your proposals\") |\n"
    "| **AI Translate** | Language page: the switch that shows vendor-typed text in the app language | Same approval |\n"
    "| **Chip** | Code name for the 36-tall pill used to pick one choice (filters, sort, price, day, time) | Same approval |\n"
    "| **Shortcut cards** | Customer app Home: the two side-by-side cards, Request now and Look Around (the Home widget Request now switches them) | Interface rule (home screen of widgets); same approval; built in Phase 29A |\n"
    "| **Notification prompt** | Customer app Home: the card with a Turn on button, shown while push is off | Same approval; to be built in Phase 29B |\n"
    "| **Header buttons** | Customer app Home header: Scan, Rewards (the coins) and Account (the profile picture); each opens the screen with that name | Same approval; built in Phase 29A |\n"
)
p.replace_once("docs/MASTER_PLAN.md", "\n\n**Website menu names that already exist and stay as they are**", "\n" + new_rows.rstrip("\n") + "\n\n**Website menu names that already exist and stay as they are**", done_if="| **Shortcut cards** |")

# (b) the word Vendor
plan = (ROOT / "docs/MASTER_PLAN.md")
cur = p._current(plan)
lines = cur.split("\n")
targets = ("| 5 | Request now (offers", "| 6 | Website (apps/web", "Phase 3b/5/6 notes:", "- AI Translate: customers see provider-typed")
total = 0
for t in targets:
    idx = [i for i, l in enumerate(lines) if l.startswith(t)]
    if len(idx) != 1 and not all("provider" not in lines[i].lower() for i in idx):
        p.abort(f"MASTER_PLAN line starting {t!r} found {len(idx)} times")
    for i in idx:
        lines[i], n = vendorize(lines[i])
        total += n
p._set(plan, "\n".join(lines))
print(f"MASTER_PLAN: {total} replacements")

rd = ROOT / "readme.txt"
cur = p._current(rd)
lines = cur.split("\n")
start = next((i for i, l in enumerate(lines) if l.strip().startswith("== Unreleased")), None)
if start is None:
    p.abort("readme.txt: no '== Unreleased' heading")
end = next((i for i in range(start + 1, len(lines)) if lines[i].strip().startswith("== ")), len(lines))
rtotal = 0
for i in range(start + 1, end):
    lines[i], n = vendorize(lines[i])
    rtotal += n
print(f"readme.txt unreleased entries: {rtotal} replacements")
lines.insert(start + 1, "  2026-12-16  Names (docs only): Language, App language, AI Translate, Chip, Shortcut cards, Notification prompt and Header buttons are now in the Names table, and the word provider is now vendor in the plan notes and in these unreleased entries.")
p._set(rd, "\n".join(lines))

# (c) STATUS
p.replace_once("docs/STATUS.md", "- Names (2026-12-15): **Busy**, **Free** approved and added to the Names table.",
               "- Names (2026-12-16): approved with \"use your proposals\" and added to the Names table: Language, App language, AI Translate, Chip, Shortcut cards, Notification prompt, Header buttons. The word \"provider\" became \"Vendor\" in the plan notes (phase 3b/5/6 and section 17) and the unreleased changelog entries. Still open: the Interface rule line that writes the vendor tabs as \"provider Home, Jobs...\" (the Master decides the wording).\n- Names (2026-12-15): **Busy**, **Free** approved and added to the Names table.",
               done_if="- Names (2026-12-16):")
p.apply()
