"""Patch 279: docs for Translations step 3a (migration 0081 on TEST, patch 278)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("279_translation_tools_docs")
p.replace_once("docs/STATUS.md", "- Translations, step 2 of 5 (2026-12-18, migration 0080 on TEST):", """- Translations, step 3a of 5, the plumbing for the editor (2026-12-18, migration 0081 on TEST, patch 278): `languages_for_franchise` (the Country's languages in the Master's order; every active language for an item that belongs to everyone), `delete_translation` (not English, not Thai), the translation cache accepts any language code, and the `translate-text` function (source changed, NOT redeployed) now takes any language the Master switched on and reads its English name from the languages table. Shared code: `packages/types/src/translations.ts` and `createTranslationsApi` (languages, list, save, remove, translateMissing = Translate all: fills only empty places, never replaces a text, reports a language that failed). Step 3b, the editor with language chips on Promos and Notices, is next; it replaces the Thai boxes. Needs the Master's answer: Translate all fills every language the item may use (my default) or only ticked ones.
- Translations, step 2 of 5 (2026-12-18, migration 0080 on TEST):""")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-18  Translations (step 3a of 5, no screen yet): remove a translation, the list of languages an item may use, and the translate function accepts any language the Master switched on\n")
p.apply()
