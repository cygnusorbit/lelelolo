"""Phase 8e (part 2): changelog, STATUS, RUNBOOK and TEST_CHECKLIST for the whole of Phase 8 (reviews and ratings).
The last Unreleased changelog line is the commit message: "Phase 8: reviews and ratings".
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_57_reviews-docs.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch, ROOT

p = Patch("2026-12-11_57_reviews-docs")

p.replace_once("readme.txt", "  2026-12-11  Phase 8 (part 1): reviews and ratings in the database\n",
"""  2026-12-11  Customer app: the shop page now shows the review profile (average, a bar per star count, the topics people mention) with sorting (relevant, newest, highest, lowest) and filters (stars, only with photos, topic), "Helpful" and "Report" buttons, and the shop's public reply. After a finished order the customer can write a review (stars, text, up to 5 topics as slide toggles, up to 4 photos); the written review and the shop's reply are shown afterwards. "Top rated" now sorts by the real average (shown from 3 reviews).
  2026-12-11  Provider app: a Reviews screen lists the shop's reviews and lets the shop answer each one once, in public; after a finished order the provider can rate the customer privately (only the provider and the admins can read it).
  2026-12-11  Website: new Reviews page (franchise staff and Master): queue of reported reviews (hide or keep), hidden reviews with Restore, and for the Master the list of review topics (add, switch on or off). The apps show everything in Thai and English; new shared code has tests (reviews client, rating numbers, error wording, discovery ratings).
  2026-12-11  Phase 8: reviews and ratings
""")

p.replace_once("docs/STATUS.md", "## Phase 8 (2026-12-11, in progress)\n", "## Phase 8 (2026-12-11)\n")
p.replace_once("docs/STATUS.md", "- Done on TEST: migration 0012 applied. 14 new database tests plus the old 124 pass in the scratch database.\n- Still to build (8c-8e): shared types and client calls; customer screens (write a review after a done order, review profile on the shop page, helpful and report buttons, real Top rated sort); vendor screens (read reviews, reply, rate a customer); admin Reviews page (queue of reports, hide and restore, tag list); Thai and English text; tests.\n",
"""- Done on TEST: migration 0012 applied. 14 new database tests plus the old 124 pass in the scratch database (138).
- Built (8c): `packages/types/src/reviews.ts` (rows, views, rating numbers, draft checks, topic and reason labels; `friendlyOrderError` knows the review errors), `packages/supabase/src/reviews.ts` (`createReviewsApi`: public list, stats, my review, submit with photo upload and clean-up, reply, helpful, report, rate customer), hooks `useVendorReviews` and `useShopReviews`, and `listingsFromRows` now takes the rating rows so the map cards and the Top rated sort use real numbers (the catalog still loads if ratings fail).
- Built (8d): shared parts in `packages/ui/src/ReviewViews.tsx` (StarRating, StarInput, ReviewSummary, ReviewCard, ReviewList, WriteReviewCard, RateCustomerCard; topics are slide toggles); `TextField` has an optional `multiline`. Customer app: `VendorReviews` at the bottom of the shop page (`order/[vendorId]`), `OrderReview` on a done order. Provider app: `reviews` screen (reply once, in public) and `RateCustomer` on a done order.
- Built (8e): website page `/franchise/reviews` (Reviews in the menu): open reports with Hide review or Keep, hidden reviews with Restore, and for the Master the topic list. English only, like the rest of the website.
- Decisions: review photos are public (they appear on the shop page); the shop can answer once and cannot edit the answer; a customer cannot edit a review after posting (not in the plan); new topics added by the Master show as plain words until a Thai and English label `tag.<code>` is added to the catalog.
- Not built: photo screening (needs the paid image service), push message for a new review, reviewer levels (Phase 12), AI summary (Release 2), editing a reply.
- Needs a manual check in the Simulator (see docs/TEST_CHECKLIST.md, Phase 8): the screens were type-checked and the shared logic is tested, but not yet clicked through.
""")

p.replace_once("docs/RELEASE_RUNBOOK.md", "- Reviews (migration 0012): apply it before the apps that use reviews. It adds the public bucket `review-photos` when the storage schema exists. The Master adds the coin rules `review_written`, `review_with_photo` and `review_5_star` in the admin Rewards page.",
"- Reviews (migration 0012): apply it before the apps that use reviews (the new apps show no reviews, and the catalog shows no stars, until it is applied). It adds the public bucket `review-photos` when the storage schema exists. The Master adds the coin rules `review_written`, `review_with_photo` and `review_5_star` in the admin Rewards page. Moderation is on the website page Reviews (franchise staff and Master). A new review topic needs a Thai and English label `tag.<code>` in packages/i18n/src/messages before it reads nicely in the apps.")

CHECK = """
## Phase 8 reviews (to run by hand; not run yet)
1. [ ] Customer: finish an order (vendor marks it done with a proof photo). On the customer's order screen a "How was the service?" card appears; before the order is done it does not.
2. [ ] Post 5 stars with text, two topics (slide toggles) and one photo. The card turns into "Your review" with the photo; reopening the order still shows it, and no second form appears.
3. [ ] Provider app, Reviews: the review shows (first name only, topic labels, photo). Type a reply and Post reply: the reply shows under the review and the box is gone.
4. [ ] Customer shop page (bottom): the reply shows under the review. With 3 or more reviews the Look Around card shows the star average and Top rated sorts by it.
5. [ ] Second customer account: Helpful on that review turns the button dark and the count goes up by 1; tapping again undoes it. Your own review cannot be marked helpful (a plain message is shown).
6. [ ] Same account: Report, choose Spam. "Thanks. Our team will take a look." shows. On the website Reviews page the report is in the queue; Hide review removes the review from the shop page and the stars drop; Restore on Hidden reviews brings it back.
7. [ ] Filters on the shop page: tap a star bar, a topic, "Only reviews with photos", and each sort. The list changes and tapping the same bar again clears it.
8. [ ] Provider app, finished order: Rate this customer (stars and a note) saves once; the card then says it was saved. The customer app never shows this rating.
9. [ ] Switch both apps to Thai: every new screen, topic label and error is Thai; switch back to English.
10. [ ] Turn the phone offline and post a review: a plain error message is shown and no photo is left in the public bucket review-photos for that attempt.
"""
cur = (ROOT / "docs/TEST_CHECKLIST.md").read_text(encoding="utf-8")
if "## Phase 8 reviews" not in cur:
    p.replace_once("docs/TEST_CHECKLIST.md", "- Tooling note: the Simulator typing tool turns the digit 0 into the letter a and opens the accent popup, so offers were typed without zeros (445). This is a test-tooling issue, not an app bug.\n",
                   "- Tooling note: the Simulator typing tool turns the digit 0 into the letter a and opens the accent popup, so offers were typed without zeros (445). This is a test-tooling issue, not an app bug.\n" + CHECK)
p.apply()
print("\n".join(p.notes))
