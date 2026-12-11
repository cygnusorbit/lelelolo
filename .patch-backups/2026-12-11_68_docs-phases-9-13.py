"""Docs for Phases 9-13: readme.txt changelog (Unreleased), STATUS, RUNBOOK, TEST_CHECKLIST.
Follows the changelog format in readme.txt (Unreleased block above the newest release; last line = commit message)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("2026-12-11_68_docs-phases-9-13")
MSG = "Phases 9-13: platform basics, order trust, shop front, rewards and invites, admin pages"

LOG = """  == Unreleased (goes into the next major push) ==
  2026-12-11  Phase 9, platform basics (migration 0013): notification settings (orders, chat, alerts, promotions), an in-app notification list with read marks, "send feedback" and "report a problem", block a person (chat only), report content with a moderation queue, a data export, an account deletion request (the shop is hidden at once; a person finishes it), and consent records. Settings, Notifications and Safety screens in both apps. 18 new database tests.
  2026-12-11  Phase 10, order trust (migration 0014): the customer can reschedule within the franchise rule, the provider can report a late customer, the customer can report a no-show after a grace time, late cancels and no-shows give the provider a strike that lowers a reliability score (the franchise can remove a strike), and a "check my order" card in both apps. 18 new database tests.
  2026-12-11  Phase 11, provider shop front and cart (migration 0015): shop description, address or "comes to you", sections that group services, stock and "sold out" or "not today" switches, coupons, an order with several items plus pickup or at-my-place and a coupon code (price still worked out by the database), follow a shop, and a public web page for a shop (/shop/<id>, no sign-in). Shop front screen in the provider app; the customer order screen shows sections, sold-out items, the fulfilment choice and the coupon field. 16 new database tests.
  2026-12-11  Phase 12, rewards and invites (migrations 0016, 0017, 0018): levels and XP, rewards that can be held for a number of days after a finished order and are released when no dispute is open, an automatic limit of 20 rewards a day with a flag for the franchise, order disputes (30 days from the order), invite codes for providers and "invite a handyman" for customers (5 a day, 30 in total, rewards after the invited provider finishes a first job), a rewards screen with a pop-up for new rewards in both apps, and "most wanted" demand logging (service kind only, no person and no place). Master tools: reverse a reward, resolve a flag, a cost report. Deletion requests can be finished by the Master. 15 new database tests.
  2026-12-11  Phase 13, admin website: new franchise pages Moderation (reported content, feedback and support, disputes with "rewards stand" or "take rewards back", reward flags and, for the Master, account deletion requests), Most wanted services, and Order rules (reschedule, no-show and late-cancel minutes per franchise, plus strikes with Remove). The Master Rewards page now lists every reward action, takes XP and hold days, and shows what rewards cost in the last 30 days.
  2026-12-11  Not built yet (needs outside accounts or devices, or was left out on purpose): background tracking, an Android build, removing the sign-in account itself (needs the service key; the Master finishes deletions by hand), legal text, shop logo and banner upload, QR code posters and deep-link invites, onboarding screens, analytics events, a feedback button on every screen, and missions and contests.
  2026-12-11  """ + MSG + """
"""
p.replace_once("readme.txt", "CHANGELOG\n  == 0.0.8 (released 2026-12-11) ==\n", "CHANGELOG\n" + LOG + "  == 0.0.8 (released 2026-12-11) ==\n")

STATUS = """## Phases 9-13 (2026-12-11, built together, goes out as one push)
- Migrations 0013 to 0018 are applied on the TEST project (0018 only pins the search path of app.level_for). Apply them in order before using the new apps.
- 9 platform basics (0013): notification prefs, notification list, feedback, blocking (chat only), content reports, data export, account deletion request, consents. Screens: Settings, Notifications, Safety in both apps.
- 10 order trust (0014): reschedule window, no-show report after a grace time, late-cancel and no-show strikes, reliability score view, franchise rules `reschedule_window_minutes`, `no_show_grace_minutes`, `late_cancel_minutes`.
- 11 shop front and cart (0015): shop description and address, sections, stock and availability, coupons, favourites, several items in one order with a fulfilment choice and a coupon, public page `apps/web/src/app/shop/[id]`. The cart is one order with several items; there is no saved cart between visits.
- 12 rewards and invites (0016, 0017): XP and levels (level = 1 + floor(sqrt(xp / 100))), held rewards (`hold_days` per rule), 20 rewards a day cap with a flag, disputes (open within 30 days of the order being created), invite codes (V... for providers, H... for handymen), unmet demand (service kind and a coarse 0.05 degree cell only, never a person), Master tools. Blocking affects chat only.
- 13 admin website: franchise pages Moderation, Most wanted, Order rules; Master Rewards page with XP, hold days and a cost report. The Overview dashboard (franchise_stats) was not extended.
- Decisions to copy into docs/MASTER_PLAN.md and the Project design doc: deletion is a request finished by an admin; the searcher's location is still never stored; reward holds are per rule; the 20-a-day cap is fixed in the database; the dispute window is 30 days from order creation (orders have no done timestamp).
- Not built (Phase 14 and later): background tracking (needs a development build and a paid Apple account), Android build, deleting the sign-in account itself (needs the service key, never used here), legal text, shop logo and banner upload, QR codes and deep-link invites, onboarding, analytics events, a feedback button on every screen, missions and contests, automatic reminder follow-ups, "many accounts from one device" flag.
- Needs a manual check in the Simulator (docs/TEST_CHECKLIST.md, Phases 9-13): the screens typecheck and the shared logic and database rules are tested, but none of it was clicked through.

"""
p.replace_once("docs/STATUS.md", "## Phase 8 (2026-12-11)\n", STATUS + "## Phase 8 (2026-12-11)\n")

RUN = "- Sign-out: the Sign out button (customer My orders, vendor Shop profile) removes this phone's token before signing out. To check on a phone: sign out, then queue a notification for that account; nothing should arrive.\n"
p.replace_once("docs/RELEASE_RUNBOOK.md", RUN, RUN + """- Phases 9-13 (migrations 0013 to 0018): apply them to a project in order, after 0012 and before using the new apps (the new apps call functions that exist only after them). 0016 drops and recreates app.award, so apply it when nobody is placing orders. Reward rules for the new actions are added by the Master in the admin Rewards page (0016 seeds the three invite rules). Account deletion: the Master sees the request on the website Moderation page, removes the sign-in account in the Supabase dashboard (the service key is never used by the apps), then marks the request as done. Real delivery of push for the new events needs the same push setup as section 4.
""")

CHK = "10. [ ] Turn the phone offline and post a review: a plain error message is shown and no photo is left in the public bucket review-photos for that attempt.\n"
p.replace_once("docs/TEST_CHECKLIST.md", CHK, CHK + """
## Phases 9-13 (to run by hand; not run yet)
1. [ ] Settings (both apps): switch each notification type off and on; the choice stays after reopening. Notifications screen lists new events and marks them read.
2. [ ] Safety: block a person, then chat with them: messages are refused. Unblock restores chat. Report a message; the report shows on the website Moderation page and Act or Dismiss clears it.
3. [ ] Send feedback and a problem report; both show in Moderation, and Close removes them.
4. [ ] Order trust: reschedule inside and outside the franchise window; report a no-show before and after the grace time; the provider gets a strike only after the grace time. Order rules page: change the minutes and repeat; Remove strike restores the score.
5. [ ] Provider Shop front: add a section, move a service into it, set stock 1 and order it: the second order says sold out. Create a coupon and use it once.
6. [ ] Customer order screen: pick several items, a fulfilment choice and a coupon; the price shown equals the price on the order. Follow a shop; open the public page /shop/<id> in a browser without signing in.
7. [ ] Finish an order: rewards appear with a pop-up; with hold days set the reward shows as on hold and is released later. Open a dispute within 30 days: it blocks release; "take rewards back" reverses them.
8. [ ] Invite a handyman (customer) and enter a provider code (vendor); rewards follow the invited provider's first finished job. The 6th invite in a day is refused.
9. [ ] Look Around with a category that has no provider: Most wanted on the website counts it (no person, no place).
10. [ ] Settings: Request account deletion; the shop disappears from Look Around; the Master marks it done on Moderation.
11. [ ] Switch both apps to Thai: every new screen and error is Thai.
""")
p.apply()
