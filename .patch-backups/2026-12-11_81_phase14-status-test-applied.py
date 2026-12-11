"""Phase 14: migration 0019 is now applied on the TEST project (checked: default colours, widget lists, contrast maths, guests cannot read the inbox or change colours; security advisor shows no new issue). STATUS updated.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_81_phase14-status-test-applied.py"""
import sys, pathlib, os, shutil, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch as P, ROOT
p = P('2026-12-11_81_phase14-status-test-applied')
p.replace_once('docs/STATUS.md', '- Not verified: nothing was opened in the Simulator or a browser against Supabase; migration 0019 is not on the TEST project; Thai layouts not seen (tab labels and stat cards wrap to two lines by design).', '- Done on TEST (2026-12-11): migration 0019 applied and checked (default colours, both widget lists, contrast maths equal to packages/tokens, guests cannot read the inbox or change colours; security advisor: only the intended public read of colours and widgets is new).\n- Not verified: nothing was opened in the Simulator or a browser against Supabase; Thai layouts not seen (tab labels and stat cards wrap to two lines by design).')
p.replace_once('docs/STATUS.md', '- YOU, after this lands: `npm install` (the apps now declare @expo/vector-icons and @lelelolo/discovery, both already installed; commit package-lock.json), apply migration 0019 to TEST, then run docs/TEST_CHECKLIST.md "Phase 14".', '- YOU, after this lands: `npm install` (the apps now declare @expo/vector-icons and @lelelolo/discovery, both already installed; commit package-lock.json), then run docs/TEST_CHECKLIST.md "Phase 14" (0019 is already on TEST).')
p.apply()
