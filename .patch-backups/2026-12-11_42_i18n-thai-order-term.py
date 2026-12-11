"""Phase 7e: one Thai word for "order" in the app: คำสั่งซื้อ everywhere (it was a mix of คำสั่ง and คำสั่งซื้อ).
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_42_i18n-thai-order-term.py"""
import re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch, ROOT

p = Patch("i18n-thai-order-term")
rel = "packages/i18n/src/messages/th.ts"
cur = (ROOT / rel).read_text(encoding="utf-8")
new, n = re.subn(r"คำสั่ง(?!ซื้อ|จอง)", "คำสั่งซื้อ", cur)
if n == 0:
    p.abort("no standalone คำสั่ง found (already applied?)")
p.replace_once(rel, cur, new)
p.notes.append(f"{n} replacements")
p.apply()
