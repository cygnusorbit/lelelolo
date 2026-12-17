import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("217_docs_profile_photo")
p.replace_once("docs/MASTER_PLAN.md",
 "| **Service photo** (Add photo, Change photo, Remove photo) | Vendor app, Catalogue of services: one picture per service; shown on the shop page and as Most popular picture cards |",
 "| **Service photo** (Add photo, Change photo, Remove photo) | Vendor app, Catalogue of services: one picture per service; shown on the shop page and as Most popular picture cards. The same three button names are used for the customer's profile photo on Edit profile (Customer app), shown on the Account profile card |")
p.replace_once("docs/STATUS.md",
 "- Not done: road route on the order page, saved payment cards (Release 2).",
 "- Customer profile photo (patch 216, migration 0060, applied to TEST): Edit profile has Add photo / Change photo / Remove photo; the picture shows on the Account profile card. The file goes to the public avatars bucket in the person's own folder; the path can only be set by set_my_avatar. Not verified on a phone.\n- Not done: road route on the order page, saved payment cards (Release 2). Waiting for the user's decisions: Country theme and banners, auto-ranking and pinned vendors, review ranking, profile rank tiers and star rank, custom category icons.")
p.replace_once("docs/TEST_CHECKLIST.md", "74. [ ] Website:", "75. [ ] Customer app, Account, Edit profile: Add photo picks a square picture and it shows on the Account profile card; Change photo replaces it; Remove photo goes back to the initial letter. A denied photo permission shows a message.\n74. [ ] Website:")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Profile photo (migration 0060): customers can add, change or remove a photo on Edit profile, and it shows on the Account profile card\n")
p.apply()
