"""Patch 254: docs for the linked date checks."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("254_docs_linked_checks")
p.replace_once("docs/STATUS.md", "Next step: linked checks (price and date pairs), then the discount price (migration 0073).",
 "Linked checks (patch 253): Promo First day / Ends on, Sponsored First day / Last day and Pro until are date pickers that say what is wrong (last day before first day; Pro date in the past or more than 3 years ahead, counted in the Country's time zone). The price pair (discount below the normal price) comes with the discount price. Next step: discount price (migration 0073).")
p.replace_once("docs/TEST_CHECKLIST.md", "90. [ ] Smart fields", """91. [ ] Linked dates (website): Admin, Ranking, Sponsored vendors: pick a Last day before the First day: a red message shows and Sponsor vendor stays off. Same in Promos (First day, Ends on). Vendors and Pro: pick yesterday, or a date 4 years ahead: a message shows and Give Pro stays off; today works.
90. [ ] Smart fields""")
p.replace_once("readme.txt", "  2026-12-16  Smart form fields:", "  2026-12-16  Linked date checks: promo, sponsored vendor and Pro dates are date pickers that refuse a last day before the first day and a Pro date in the past\n  2026-12-16  Smart form fields:")
p.apply()
