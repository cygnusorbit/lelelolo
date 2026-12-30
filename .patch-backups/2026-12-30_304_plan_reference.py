"""Patch 304 - the Shop currency row of the Names table points to the right plan section.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-30_304_plan_reference.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('304_plan_reference')
p.replace_once('docs/MASTER_PLAN.md', '| Section 4, Country basics, Prices; approved 2026-12-30;', '| Section 7, Release 1, Foundation, Prices; approved 2026-12-30;')
p.apply()
