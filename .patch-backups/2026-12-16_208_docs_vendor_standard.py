import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("208_docs_vendor_standard")
p.replace_once("docs/STATUS.md",
 "- Not done: route map on the order page (orders keep only a rounded, optional location), saved payment cards (Release 2).",
 "- Vendor app audit against MASTER_PLAN section 3 and section 16 (patch 207): every plan feature has a screen; Catalogue and Schedule day cards now use the shared Card (radius 16, padding 16), and the Earnings chart no longer uses literal sizes. No hard-coded colours or fonts were found in apps/vendor. Not verified on a phone.\n- Not done: route map on the order page (orders keep only a rounded, optional location), saved payment cards (Release 2).")
p.replace_once("docs/TEST_CHECKLIST.md",
 "71. [ ] Favourites shows each shop",
 "72. [ ] Vendor app: the Catalogue service cards and the Schedule day cards look like other cards (white, 1 px border, rounded 16); the Earnings chart bars still line up.\n71. [ ] Favourites shows each shop")
p.replace_once("readme.txt",
 "  == Unreleased (goes into the next major push) ==\n",
 "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Vendor app tidy: service and schedule cards use the standard card box and the earnings chart uses the standard spacing, so the Vendor app matches the rest of the app\n")
p.apply()
