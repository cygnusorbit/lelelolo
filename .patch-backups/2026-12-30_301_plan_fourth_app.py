"""Patch 301 - docs/MASTER_PLAN.md section 10: mention the fourth app (Kitchen / BackStore).
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-30_301_plan_fourth_app.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch
p = Patch('301_plan_fourth_app')
OLD = "public shop pages), built from one shared codebase."
NEW = OLD + " A fourth, the Kitchen / BackStore app, was added on 2026-12-30."
p.replace_once('docs/MASTER_PLAN.md', OLD, NEW)
p.apply()
