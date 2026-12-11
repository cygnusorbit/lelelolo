"""Phase 7e: the coverage test reads files, so packages/i18n needs Node's types (same version as packages/db-tests).
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_44_i18n-node-types.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("i18n-node-types")
p.replace_once("packages/i18n/package.json", '"devDependencies": { "@types/react"', '"devDependencies": { "@types/node": "^22.0.0", "@types/react"')
p.apply()
