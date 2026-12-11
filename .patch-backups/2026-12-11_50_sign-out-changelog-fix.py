"""Phase 7 was already released as 0.0.6 while the sign-out work was in progress, so the sign-out lines move out of the 0.0.6 block into a new Unreleased block.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_50_sign-out-changelog-fix.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch, ROOT

p = Patch("sign-out-changelog-fix")
cur = (ROOT / "readme.txt").read_text(encoding="utf-8")
lines = cur.split("\n")
sign = next(l for l in lines if l.startswith("  2026-12-11  Sign-out button in both apps"))
p.replace_once("readme.txt", sign + "\n  2026-12-11  Phase 7: Thai and English in both apps, and a sign-out button that removes the push token\n", "  2026-12-11  Phase 7: Thai and English in both apps\n")
p.replace_once("readme.txt", "CHANGELOG\n  == 0.0.6 (released 2026-12-11) ==\n", "CHANGELOG\n  == Unreleased (goes into the next major push) ==\n" + sign + "\n  2026-12-11  Sign-out button that removes the push token\n  == 0.0.6 (released 2026-12-11) ==\n")
p.apply()
