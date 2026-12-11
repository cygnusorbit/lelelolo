"""Phase 7e: adds the npm script i18n:export (promised in the th.ts header comment) that writes docs/i18n-review.csv for a Thai reviewer.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_41_i18n-export-script.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("i18n-export-script")
p.replace_once("package.json", '    "docs:check": "python3 scripts/check-docs.py"\n', '    "docs:check": "python3 scripts/check-docs.py",\n    "i18n:export": "node packages/i18n/scripts/export-review.mjs"\n')
p.apply()
