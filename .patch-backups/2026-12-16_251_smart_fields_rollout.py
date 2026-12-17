"""Patch 251 (smart fields, phase 2): every TextField and web Field names its kind. Rules are by the field's own keyboard and label; the printed list shows each decision. Re-running skips fields that already have a kind."""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch, ROOT
p = Patch("251_smart_fields_rollout")
LIST_ONLY = os.environ.get("LIST_ONLY") == "1"

# whole numbers can be long (bank account, tax ID): the preset allows 20 digits
p.replace_once("packages/types/src/fieldKinds.ts", "integer: { ...BASE, keyboard: 'number-pad', inputMode: 'numeric', autoCapitalize: 'none', autoCorrect: false, maxLength: 9 },", "integer: { ...BASE, keyboard: 'number-pad', inputMode: 'numeric', autoCapitalize: 'none', autoCorrect: false, maxLength: 20 },")

SKIP_FILES = ("apps/web/src/components/ui.tsx", "packages/ui/src/TextField.tsx", "apps/web/src/components/IconPicker.tsx")
SKIP_LABELS = ("voucher.vendor.price", "Phone code", "shop.coupons.value", "Order (lower")
MONEY = re.compile(r"currency|Minimum payout|Payment|monthly price|are worth|Minimum order|Refund|Amount|\.price|budget|yourPrice|Price", re.I)
decisions = []

def attr(tag, name):
    m = re.search(name + r"=(?:\"([^\"]*)\"|\{([^}]*(?:\{[^}]*\}[^}]*)*)\})", tag)
    return (m.group(1) if m.group(1) is not None else m.group(2)) if m else ""

def decide(rel, tag):
    label = attr(tag, "label")
    mode = attr(tag, "inputMode") or attr(tag, "keyboardType").strip("'")
    typ = attr(tag, "type")
    mode = mode.strip("'\" ")
    if any(s in label or s in tag for s in SKIP_LABELS): return None
    if typ in ("date", "datetime-local"): return None
    if mode in ("decimal", "decimal-pad"):
        if "%" in label: return "percent"
        return "money" if MONEY.search(label) else None
    if mode in ("numeric", "number-pad"):
        return "money" if re.search(r"\.price|Monthly price", label) and False else "integer"
    if mode in ("tel", "phone-pad") or typ == "tel": return "phone"
    if mode == "email-address" or typ == "email": return "email"
    if mode: return None
    if re.search(r"\bpassword\b", label, re.I): return "password"
    # Only a person's name is a "name" (it sets the name autofill); plan, category and campaign names are plain text. Codes stay plain: some are lower case, some upper.
    if re.search(r"Display name|acct\.name|aff\.pay\.name|invite\.handyman\.name", label): return "name"
    if re.search(r"Website address|Invitation link address", label): return "url"
    return None

TAG = re.compile(r"<(TextField|Field)\b((?:(?!/>)[\s\S])*?)/>")
for top in ("apps", "packages"):
    for dirpath, dirnames, files in os.walk(ROOT / top):
        dirnames[:] = [d for d in dirnames if d not in {"node_modules", ".next", "ios", "android", "dist", ".expo"}]
        for fn in files:
            if not fn.endswith(".tsx"): continue
            path = ROOT / dirpath / fn
            rel = str(path.relative_to(ROOT))
            if rel in SKIP_FILES: continue
            cur = path.read_text(encoding="utf-8")
            if "<TextField" not in cur and "<Field" not in cur: continue
            def sub(m):
                tag = m.group(2)
                if re.search(r"\bkind=", tag): return m.group(0)
                kind = decide(rel, tag)
                if kind is None: return m.group(0)
                extra = ""
                if kind == "money" and rel.endswith("BillingSettingsCard.tsx"): extra = " currency={currency}"
                if kind == "money" and rel.endswith("BillingReportCard.tsx"): extra = " currency={i.currency}"
                decisions.append((rel, kind, attr(tag, "label")[:55]))
                return f"<{m.group(1)} kind=\"{kind}\"{extra}{tag}/>"
            new = TAG.sub(sub, cur)
            if new != cur and not LIST_ONLY: p._set(path, new)
for rel, kind, label in sorted(decisions): print(f"{kind:8} {rel.replace('apps/','').replace('packages/','')}  {label}")
print(f"{len(decisions)} fields get a kind")
if not LIST_ONLY: p.apply()
