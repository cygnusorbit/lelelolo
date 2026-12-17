"""Patch 241 (docs only): migrations 0070, 0071 and 0072 are applied to TEST."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("241_status_applied")
p.replace_once("docs/STATUS.md", "migration 0071; apply to TEST pending)", "migration 0071, applied to TEST 2026-12-16)")
p.replace_once("docs/STATUS.md", "migration 0070; apply to TEST pending)", "migration 0070, applied to TEST 2026-12-16)")
p.replace_once("docs/STATUS.md", "migration 0072, NOT yet applied to TEST)", "migration 0072, applied to TEST 2026-12-16)")
p.apply()
