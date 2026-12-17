import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("233_docs_country_language")
p.replace_once("docs/MASTER_PLAN.md", "Currency and default language are stored only: prices still use baht and the apps still follow the phone's language until Release 6 |", "The default language is used: a person who never picked a language in the app gets the language of their territory's Country (a change of the phone's own language setting still wins, and a language picked in the app always wins). Currency is stored only: prices still use baht until Release 6 |")
p.replace_once("docs/STATUS.md", "- Countries (patch 230,", "- Country default language (patch 232, migration 0068, applied to TEST): customer and vendor apps open in the Country's default language until the person picks one in Account. Not verified on a phone.\n- Countries (patch 230,")
p.replace_once("docs/TEST_CHECKLIST.md", "82. [ ] Website, Admin, Countries:", "83. [ ] Country default language: set Thailand's default language to Thai, sign in with a new install on an English phone: the app opens in Thai. Pick English in Account: it stays English after a restart. Changing the phone's own language for the app still wins.\n82. [ ] Website, Admin, Countries:")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Country default language (migration 0068): the apps open in the language of the person's Country until they pick one\n")
p.apply()
