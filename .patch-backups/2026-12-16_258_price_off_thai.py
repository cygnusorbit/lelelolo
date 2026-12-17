"""Patch 258: the Thai text of price.off must be in Thai script (i18n catalog test)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("258_price_off_thai")
p.replace_once("packages/i18n/src/messages/th.ts", "  'price.off': '-{{n}}%',", "  'price.off': 'ลด {{n}}%',")
p.apply()
