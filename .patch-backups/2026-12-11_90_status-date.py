"""Docs: STATUS 'Last updated' moved to 2026-12-12 (docs:check warned it was older than the newest changelog entry).
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_90_status-date.py"""
import sys, pathlib, os, shutil, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch as P, ROOT
p = P('2026-12-11_90_status-date')
p.replace_once('docs/STATUS.md', 'Last updated: 2026-12-11\n', 'Last updated: 2026-12-12\n')
p.apply()
