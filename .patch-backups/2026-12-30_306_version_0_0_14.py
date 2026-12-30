"""Patch 306 - version 0.0.13 to 0.0.14 (asked by the user 2026-12-30), the same places scripts/update_version.py changes.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-30_306_version_0_0_14.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch, ROOT

OLD, NEW, DAY = '0.0.13', '0.0.14', '2026-12-30'
p = Patch('306_version_0_0_14')
files = [ROOT / 'package.json']
for pattern in ('apps/*/package.json', 'packages/*/package.json', 'apps/*/app.json'):
    files += sorted(ROOT.glob(pattern))
for f in files:
    if '"version"' in f.read_text(encoding='utf-8'):
        p.replace_once(f.relative_to(ROOT).as_posix(), f'"version": "{OLD}"', f'"version": "{NEW}"')
p.replace_once('readme.txt', f'Version: {OLD}', f'Version: {NEW}')
p.replace_once('readme.txt', '  == Unreleased (goes into the next major push) ==', f'  == {NEW} (released {DAY}) ==')
p.replace_once('docs/STATUS.md', f'Current version: {OLD}', f'Current version: {NEW}')
p.apply()
