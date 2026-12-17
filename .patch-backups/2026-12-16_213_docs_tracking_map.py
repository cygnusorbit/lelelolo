import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("213_docs_tracking_map")
p.replace_once("docs/MASTER_PLAN.md",
 "Not built: the route map on the order page (orders keep only a rounded location, and only if the customer shares it).",
 "While the vendor is on the way, the order page also shows a map with the vendor's live pin and the customer's own position joined by a straight line (the customer's position stays on the phone). Not built: a road route (needs a paid routing service).")
p.replace_once("docs/STATUS.md",
 "- Not done: route map on the order page (orders keep only a rounded, optional location), saved payment cards (Release 2).",
 "- Tracking map (patch 212): while the vendor is on the way, the customer's order page shows the vendor's live pin and the customer's own position with a straight line. No new data is stored or sent. A road route needs a paid routing service and is not built. Not verified on a phone.\n- Not done: road route on the order page, saved payment cards (Release 2).")
p.replace_once("docs/TEST_CHECKLIST.md", "72. [ ] Vendor app:", "73. [ ] Customer order page, vendor On my way: a map shows the vendor's pin moving and your own position with a line; the map re-fits as the vendor moves. If location permission is off, the map is hidden and only the distance card shows.\n72. [ ] Vendor app:")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Order tracking map: while a vendor is on the way, your order page shows a map with the vendor's moving pin and your own position\n")
p.apply()
