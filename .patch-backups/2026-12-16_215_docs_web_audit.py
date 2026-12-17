import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("215_docs_web_audit")
p.replace_once("docs/STATUS.md",
 "- Not done: road route on the order page, saved payment cards (Release 2).",
 "- Section 16 audit of the Customer app, shared UI and website (patch 214): no hard-coded colours, fonts or sizes in the Customer app or packages/ui. The website's literal gaps, radius, logo size and page widths now use tokens (new sizes pageForm, pageNarrow, pageWide, pageDialog). Left as they were: table and field minimum widths (120 to 260 px), because a token would change column widths.\n- Not done: road route on the order page, saved payment cards (Release 2).")
p.replace_once("docs/TEST_CHECKLIST.md", "73. [ ] Customer order page", "74. [ ] Website: sign-in, No access, Affiliate, Terms/Privacy pages and dialogs keep their widths; the shop page logo is the same size; category icon rows and the franchise payment rows are spaced as before.\n73. [ ] Customer order page")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Website tidy: page widths, spacing and the shop logo size now come from the shared size list, so the website matches the apps\n")
p.apply()
