"""Patch 298 - docs/STATUS.md: the six Edge Functions are redeployed and the key test passed.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-29_298_status_key_test_passed.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch('298_status_key_test_passed')
p.replace_once('docs/STATUS.md',
 "(found because Translate all failed in the browser; the six must be redeployed, then the key test repeated)",
 "(found because Translate all failed in the browser; the six were redeployed on 2026-12-29 and the key test then passed: Translate all on a past-dated test promo wrote the Thai text with the saved Claude key; the test promo was deleted. The OpenAI path and the billing calls from the browser are still untested)")
p.apply()
