"""Patch 318 - Status and changelog: migration 0114 is applied to TEST.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_318_0114_on_test.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('318_0114_on_test')
p.replace_once('docs/STATUS.md', "migration 0114, NOT yet applied to TEST; until then the list stays empty)", "migration 0114 applied to TEST 2026-12-31: both functions match the file, and a rolled-back trial of a decline and a customer's cancellation passed)")
p.replace_once('docs/STATUS.md', "- Next step: apply migration 0114 to TEST (needs the user's OK), finish checklist items", "- Next step: finish checklist items")
p.replace_once('readme.txt', "(migration 0114, patch 315, not yet applied to TEST)", "(migration 0114, applied to TEST; patch 315)")
p.apply()
