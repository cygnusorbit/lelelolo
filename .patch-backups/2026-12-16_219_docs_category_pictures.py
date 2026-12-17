import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("219_docs_category_pictures")
p.replace_once("docs/STATUS.md",
 "- Not done: road route on the order page, saved payment cards (Release 2). Waiting for the user's decisions: Country theme and banners, auto-ranking and pinned vendors, review ranking, profile rank tiers and star rank, custom category icons.",
 "- Category pictures (patch 218, migration 0061, applied to TEST): the Master uploads a PNG/JPG/WebP (under 500 KB) per Category on the website (Admin, Categories, Category icon). It goes to the public category-icons bucket (Master only) and is set only by set_category_icon_image. The Customer app Home grid and Search show it at the same size as the built-in icon; with no picture the built-in icon shows. Not verified on a phone or in a browser.\n- Not done: road route on the order page, saved payment cards (Release 2). Waiting for the user's decisions: Country theme and banners, auto-ranking and pinned vendors, review ranking, profile rank tiers and star rank.")
p.replace_once("docs/TEST_CHECKLIST.md", "75. [ ] Customer app, Account, Edit profile:", "76. [ ] Website, Admin, Categories, Category icon: pick a category, upload a PNG; the preview shows. Reload the customer Home: that tile shows the picture. Remove picture goes back to the built-in icon. A .svg or a file over 500 KB shows a message and is not saved.\n75. [ ] Customer app, Account, Edit profile:")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Category pictures (migration 0061): the Master can upload a picture per category on the website, shown in the customer Home and Search service grid in place of the built-in icon\n")
p.apply()
