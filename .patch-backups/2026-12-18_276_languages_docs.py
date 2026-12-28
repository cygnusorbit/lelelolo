"""Patch 276: docs for Languages phase 1 (migration 0079, applied to TEST) and the Outfit font and Grab text sizes (patches 274, 275).
Docs only: STATUS (date, new entries, the Languages plan with its open points) and the readme changelog."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("276_languages_docs")
S = "docs/STATUS.md"
p.replace_once(S, "Last updated: 2026-12-17\n", "Last updated: 2026-12-18\n")
p.replace_once(S, "- Country settings (patch 240, migration 0072,", """- Text like Grab (2026-12-18, patch 274): the text scale is now 12 / 15 / 17 / 20 / 26, measured from 36 Grab screenshots (docs/GRAB_STYLE_AUDIT.md). Seen only in tests: reload the Simulator and check. Controls (chips, pills, tab icon) were measured too and left alone: Grab's pills are not one size. Not verified: any screen on a phone.
- Outfit font (2026-12-18, patch 275, migration 0078 on TEST): a sixth font for the Master in Appearance > Text (English letters; Thai uses the phone's Thai font). Needs npm install and a new build before it shows in the apps. It is not the default, and it changes all text, not only headings (a heading-only font would be a new setting, not started).
- Languages, phase 1 of 5 (2026-12-18, migration 0079 on TEST): tables `languages` (en, th) and `country_languages` (what each Country offers; Thailand th then en, Vietnam and Japan en), functions `set_language` and `set_country_languages` (Master only), and a Country's default language is now a foreign key to `languages` instead of a check on en/th. No screen yet, and the apps and typed texts are unchanged. Next: phase 2 (a translations table, starting with Promos and Notices, with a test that moves the existing Thai texts without loss), phase 3 (one editor with language chips and Translate all replacing every Thai box), phase 4 (apps read with English fallback), phase 5 (app wording in new languages). Open: English as the base language is proposed, not confirmed; right-to-left layout is not planned; the translate-text function still only accepts en and th.
- Country settings (patch 240, migration 0072,""")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-18  Languages (database only, step 1 of 5): a list of languages and the languages each Country offers; a Country's default language must now be in the list. No screen yet\n")
p.apply()
