"""Patch 300 - docs/STATUS.md and readme.txt: migration 0110 is applied to TEST and checked.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-30_300_log_0110_applied.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch
p = Patch('300_log_0110_applied')
p.replace_once('docs/STATUS.md', "patch 299, migration 0110 WRITTEN, NOT yet applied to TEST)",
 "patch 299, migration 0110 applied to TEST 2026-12-30: the functions match the file, and a rolled-back trial of add, order, edit and remove passed)")
p.replace_once('docs/STATUS.md', "ORDER MATTERS: apply 0110 before running the new apps (they read offers.removed_at). Items a vendor removed before 0110 show once as Hidden.",
 "ORDER MATTERS on any other project: apply 0110 before running the new apps (they read offers.removed_at).")
p.replace_once('docs/STATUS.md', "- Next step: apply migration 0110 to TEST, try checklist item 95 on a phone,", "- Next step: try checklist item 95 on a phone,")
p.replace_once('readme.txt', "(migration 0110, written; not yet applied to TEST; patch 299)", "(migration 0110, applied to TEST; patch 299)")
p.apply()
