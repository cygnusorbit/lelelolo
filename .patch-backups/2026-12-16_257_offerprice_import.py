"""Patch 257: shopfront.ts uses offerPrice (patch 256) but did not import it."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("257_offerprice_import")
p.replace_once("packages/types/src/shopfront.ts", "import { labelMap } from '@lelelolo/i18n';\n", "import { labelMap } from '@lelelolo/i18n';\nimport { offerPrice } from './offerPrice';\n")
p.apply()
