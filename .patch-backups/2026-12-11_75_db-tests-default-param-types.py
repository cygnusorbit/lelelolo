"""Fix: db-tests typecheck failed (rewards.test.ts:118, TS2345 "...f9" is not assignable to "...e1").
Root cause: ID in harness.ts is `as const`, so a parameter whose type comes only from a default
(`order = ID.orderA`) accepts that ONE literal id. The parameters now say `string`.
Same pattern fixed in phase5.test.ts request() (who, cat), which would fail on its first non-default call.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_75_db-tests-default-param-types.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("2026-12-11_75_db-tests-default-param-types")
p.replace_once("packages/db-tests/src/rewards.test.ts",
    "const finish = async (order = ID.orderA) => {",
    "const finish = async (order: string = ID.orderA) => {")
p.replace_once("packages/db-tests/src/phase5.test.ts",
    "const request = (who = ID.custA, cat = CAT_PLUMB, lat = 13.7563, lng = 100.5018) =>",
    "const request = (who: string = ID.custA, cat: string = CAT_PLUMB, lat = 13.7563, lng = 100.5018) =>")
p.apply()
