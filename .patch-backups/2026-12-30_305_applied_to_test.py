"""Patch 305 - status and changelog: migrations 0111 and 0112 are applied to TEST.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-30_305_applied_to_test.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('305_applied_to_test')
p.replace_once('readme.txt', 'Shop currency (migration 0111, patch 303, not yet applied to TEST)', 'Shop currency (migration 0111, applied to TEST; patch 303)')
p.replace_once('readme.txt', 'Delivery fee and Minimum order (migration 0112, patch 303, not yet applied to TEST)', 'Delivery fee and Minimum order (migration 0112, applied to TEST; patch 303)')
p.replace_once('docs/STATUS.md', "migrations 0111 and 0112, NOT yet applied to TEST; the vendor app, the customer's request screens and the website's new cards need them)", 'migrations 0111 and 0112 applied to TEST 2026-12-30: every function matches the files, and a rolled-back trial of an item with options, a delivery fee, an order and a currency change passed)')
p.replace_once('docs/STATUS.md', "- Next step: apply migrations 0111 and 0112 to TEST (needs the user's OK), then the Kitchen / BackStore app with Manual.", '- Next step: try checklist items 96 and 97, then the Kitchen / BackStore app with Manual.')
p.apply()
