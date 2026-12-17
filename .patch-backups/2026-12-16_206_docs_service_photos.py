import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("206_docs_service_photos")
p.replace_once("docs/MASTER_PLAN.md",
 "| Interface rule (Layout follows Grab, IMG_5776 and 5778); named 2026-12-16 after the user's \"Go all\"; built in migration 0058 |",
 "| Interface rule (Layout follows Grab, IMG_5776 and 5778); named 2026-12-16 after the user's \"Go all\"; built in migration 0058 |\n| **Service photo** (Add photo, Change photo, Remove photo) | Vendor app, Catalogue of services: one picture per service; shown on the shop page and as Most popular picture cards | Interface rule (Layout follows Grab, IMG_5776); approved by the user's \"Next\" 2026-12-16; built in migration 0059 |")
p.replace_once("docs/MASTER_PLAN.md",
 "Not built: the Most popular two-column picture cards (services have no pictures yet) and the route map",
 "Services can carry a Service photo (migration 0059): it shows on the shop page, and a shop's best sellers that have a photo also show as Most popular picture cards; Favourites shows picture cards with the shop photo. Not built: the route map")
p.replace_once("docs/STATUS.md",
 "- Not done: Most popular picture cards (services have no pictures yet), route map on the order page (orders keep only a rounded, optional location), big pictures on Favourites, saved payment cards (Release 2).",
 "- Added after \"Next\" (patch 205, migration 0059, applied to TEST): Service photo (vendor Catalog Add/Change/Remove photo), photo on shop page service cards, Most popular picture cards, picture cards on Favourites. Not verified on a phone.\n- Not done: route map on the order page (orders keep only a rounded, optional location), saved payment cards (Release 2).")
p.replace_once("docs/TEST_CHECKLIST.md",
 "68. [ ] Account shows Coins and Level pills under the profile; both open Rewards.",
 "68. [ ] Account shows Coins and Level pills under the profile; both open Rewards.\n69. [ ] Vendor app, Catalogue: a saved service has Add photo; pick a picture and it shows on the service. Change photo replaces it, Remove photo clears it. A service not saved yet says to save the shop first.\n70. [ ] Customer shop page: the service shows its picture; a best-selling service with a picture also appears under Most popular as a picture card, and tapping it adds one to the order.\n71. [ ] Favourites shows each shop as a picture card (shop photo, name, and notify status or service), two per row; tapping opens the shop.")
p.replace_once("readme.txt",
 "  == Unreleased (goes into the next major push) ==\n",
 "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Service photos (migration 0059): shops add a picture to each service; it shows on the shop page, best sellers appear as Most popular picture cards, and Favourites shows picture cards\n")
p.apply()
