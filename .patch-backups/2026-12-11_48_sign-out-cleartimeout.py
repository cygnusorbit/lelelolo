"""Fix for patch 46: clearTimeout needs a defined timer under the React Native types.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_48_sign-out-cleartimeout.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("sign-out-cleartimeout")
p.replace_once("packages/supabase/src/pushHook.ts", "    clearTimeout(timer);\n", "    if (timer !== undefined) clearTimeout(timer);\n")
p.apply()
