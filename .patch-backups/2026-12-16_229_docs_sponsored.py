import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("229_docs_sponsored")
M = "docs/MASTER_PLAN.md"
p.replace_once(M, "| **Banners**, **Hero** (placement) |", "| **Sponsored** (label), **Sponsored vendors** (Master section) | Website, Admin, Ranking: the Master picks vendors and dates for the Sponsored spots on the customer front page, with a limit on how many are live at once. Cards show the label Sponsored. Set by hand, nothing is charged |\n| **Banners**, **Hero** (placement) |")
p.replace_once("docs/STATUS.md", "- Category pictures (patch 218,", "- Sponsored vendors (patch 228, migration 0066, applied to TEST): the Master sponsors vendors for a period on Admin, Ranking (limit of live ones, default 3, logged); they rank just below Pinned vendors in Recommended and show the label Sponsored on Home Nearby and Look Around cards. Set by hand, nothing charged. Still to build: Country and Country theme. Not verified on a phone or in a browser.\n- Category pictures (patch 218,")
p.replace_once("docs/TEST_CHECKLIST.md", "80. [ ] Website, Promos:", "81. [ ] Website, Admin, Ranking, Sponsored vendors: choose a vendor and Sponsor vendor. Customer Home Nearby and Look Around show it near the top with the label Sponsored; the limit shows a message when too many are live; Remove takes the label off. A vendor with a start date in the future shows no label yet.\n80. [ ] Website, Promos:")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Sponsored vendors (migration 0066): the Master sponsors vendors for a period; they rank below Pinned and carry the Sponsored label on Home and Look Around\n")
p.apply()
