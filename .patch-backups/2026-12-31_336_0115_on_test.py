"""Patch 336 - Status, changelog and checklist: migration 0115 is applied to TEST, and the Driver app is built on the Simulator.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_336_0115_on_test.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('336_0115_on_test')
p.replace_once('docs/STATUS.md', "migration 0115 NOT yet applied to TEST; it only lets the app save a push token)", "migration 0115 applied to TEST 2026-12-31; it only lets the app save a push token)")
p.replace_once('docs/STATUS.md', "- Next step: apply migration 0115 to TEST (needs the user's OK), npm install, build the Driver app, checklist item 99;", "- Next step: checklist item 99 on the Simulator (the Driver app is built; test number 0855555555, code 555555, for the driver);")
p.replace_once('readme.txt', "(apps/driver, patch 328, migration 0115 not yet applied to TEST)", "(apps/driver, patch 328, migration 0115 applied to TEST)")
p.apply()
