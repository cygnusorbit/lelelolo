"""Patch 312 - Status, changelog and readme: migration 0113 is applied to TEST.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-30_312_0113_on_test.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('312_0113_on_test')
p.replace_once('docs/STATUS.md', "migration 0113, NOT yet applied to TEST)", "migration 0113 applied to TEST 2026-12-30: all 21 functions match the file, and a rolled-back trial of invite, join, order, accept, Ready, wrong code, hand over and leave passed)")
p.replace_once('docs/STATUS.md', "- Next step: apply migration 0113 to TEST (needs the user's OK), run npm install, try checklist items 96, 97 and 98; then Lalamove, then Auto.", "- Next step: run npm install, build the tablet app (bash scripts/dev-store-build.sh), try checklist items 96, 97 and 98; then Lalamove, then Auto.")
p.replace_once('readme.txt', "migration 0113, patch 310, not yet applied to TEST)", "migration 0113, applied to TEST; patch 310)")
p.apply()
