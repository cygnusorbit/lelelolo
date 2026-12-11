"""The phone runtime has no Intl.PluralRules, so i18next logged a warning on every start. The catalog has no plural
keys, so the legacy v3 plural resolver is enough and needs no Intl support."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch
p = Patch("2026-12-11_72_i18n-plural-warning")
p.replace_once("packages/i18n/src/translator.ts", "    fallbackLng: 'en',\n", "    fallbackLng: 'en',\n    compatibilityJSON: 'v3',\n")
p.apply()
