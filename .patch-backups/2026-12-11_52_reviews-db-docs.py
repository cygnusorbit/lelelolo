"""Docs and changelog for Phase 8b (reviews in the database). The last Unreleased line is the commit message.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_52_reviews-db-docs.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("reviews-db-docs")
p.replace_once("readme.txt", "CHANGELOG\n  == 0.0.7 (released 2026-12-11) ==\n",
"CHANGELOG\n"
"  == Unreleased (goes into the next major push) ==\n"
"  2026-12-11  Reviews and ratings in the database (migration 0012): a review only after a finished order (stars, text, up to 5 tags, up to 4 photos), a public shop reply, helpful votes, reports with a moderation queue for the Master and franchise staff, private vendor ratings of customers, rating numbers per shop (average, stars, tag counts) and a public review list with sort and filters that shows first names only. Coins follow the Master's reward rules. 14 new database tests (138 in total).\n"
"  2026-12-11  Phase 8 (part 1): reviews and ratings in the database\n"
"  == 0.0.7 (released 2026-12-11) ==\n")
p.replace_once("docs/STATUS.md", "## Phase 7 (2026-12-11)\n",
"## Phase 8 (2026-12-11, in progress)\n"
"- Built so far (8b): migration 0012 `reviews`: tables `reviews`, `vendor_rating_stats`, `review_votes`, `review_reports`, `customer_ratings`, `review_tag_codes`; functions `submit_review`, `reply_to_review`, `set_review_helpful`, `report_review`, `resolve_review_report`, `set_review_status`, `rate_customer`, and the public list `vendor_reviews(vendor, sort, stars, with_photos, tag, limit, offset)`; public bucket `review-photos` (each customer writes only in their own folder). Apps never write review tables directly.\n"
"- Rules: only the customer of a done order, once per order; stars 1-5, text up to 2000, tags from `review_tag_codes` (Master can add), photos in the customer's own folder. Rating numbers are kept by a trigger from published reviews; the app shows an average only from 3 reviews (`MIN_REVIEWS_FOR_AVERAGE`). Reviewers appear by first name only. Reward rules use the actions `review_written`, `review_with_photo` (customer) and `review_5_star` (vendor); the Master sets the coins in the admin Rewards page (no rule, no coins).\n"
"- Done on TEST: migration 0012 applied. 14 new database tests plus the old 124 pass in the scratch database.\n"
"- Still to build (8c-8e): shared types and client calls; customer screens (write a review after a done order, review profile on the shop page, helpful and report buttons, real Top rated sort); vendor screens (read reviews, reply, rate a customer); admin Reviews page (queue of reports, hide and restore, tag list); Thai and English text; tests.\n"
"- Not built: photo screening (needs the paid image service), push message for a new review, reviewer levels (Phase 12), AI summary (Release 2).\n"
"- YOU, when this goes to a real project: apply migration 0012 before using the new apps.\n\n"
"## Phase 7 (2026-12-11)\n")
p.replace_once("docs/RELEASE_RUNBOOK.md", "- Order of work when moving a project forward: apply migration 0011 first,",
"- Reviews (migration 0012): apply it before the apps that use reviews. It adds the public bucket `review-photos` when the storage schema exists. The Master adds the coin rules `review_written`, `review_with_photo` and `review_5_star` in the admin Rewards page.\n"
"- Order of work when moving a project forward: apply migration 0011 first,")
p.apply()
