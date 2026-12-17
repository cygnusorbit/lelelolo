"""Patch 272 (Road route, phase 3): the Master's switch and daily limit on the website Country settings page, and the docs (Names table, STATUS, MASTER_PLAN line 442, checklist 97, changelog).
Followed: the Offer cards switch and limit on apps/web/src/app/admin/countries/page.tsx (same Switch, integer Field and limitOk pattern)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("272_road_route_web_docs")
W = "apps/web/src/app/admin/countries/page.tsx"
p.replace_once(W, "offer_cards_enabled: boolean; offer_cards_limit: number };", "offer_cards_enabled: boolean; offer_cards_limit: number; road_route_enabled: boolean; road_route_limit: number };")
p.replace_once(W, """/** The Home row Offer cards shows between 1 and 30 cards (the database checks the same). */
const limitOk = (text: string) => /^\\d+$/.test(text) && Number(text) >= 1 && Number(text) <= 30;""", """/** The Home row Offer cards shows between 1 and 30 cards (the database checks the same). */
const limitOk = (text: string) => /^\\d+$/.test(text) && Number(text) >= 1 && Number(text) <= 30;
/** Road route requests per person per day: 1 to 2000 (the database checks the same). */
const routeLimitOk = (text: string) => /^\\d+$/.test(text) && Number(text) >= 1 && Number(text) <= 2000;""")
p.replace_once(W, "offerCards: boolean; offerCardsLimit: string };", "offerCards: boolean; offerCardsLimit: string; roadRoute: boolean; roadRouteLimit: string };")
p.replace_once(W, "offer_cards_enabled, offer_cards_limit').order", "offer_cards_enabled, offer_cards_limit, road_route_enabled, road_route_limit').order")
p.replace_once(W, "offerCardsLimit: String(c.offer_cards_limit) } : null);", "offerCardsLimit: String(c.offer_cards_limit), roadRoute: c.road_route_enabled, roadRouteLimit: String(c.road_route_limit) } : null);")
p.replace_once(W, "|| !limitOk(edit.offerCardsLimit)) return;", "|| !limitOk(edit.offerCardsLimit) || !routeLimitOk(edit.roadRouteLimit)) return;")
p.replace_once(W, "offer_cards_limit: Number(edit.offerCardsLimit) }).eq(", "offer_cards_limit: Number(edit.offerCardsLimit), road_route_enabled: edit.roadRoute, road_route_limit: Number(edit.roadRouteLimit) }).eq(")
p.replace_once(W, """onChange={(v) => setEdit({ ...edit, offerCardsLimit: v })} maxLength={2} />
""", """onChange={(v) => setEdit({ ...edit, offerCardsLimit: v })} maxLength={2} />
                <Switch label="Show road route on order page" value={edit.roadRoute} onChange={(v) => setEdit({ ...edit, roadRoute: v })} />
                <Field label="Road route limit per day (1 to 2000, per person)" kind="integer" value={edit.roadRouteLimit} onChange={(v) => setEdit({ ...edit, roadRouteLimit: v })} maxLength={4} />
""")
p.replace_once(W, "|| !limitOk(edit.offerCardsLimit)} /></Row>", "|| !limitOk(edit.offerCardsLimit) || !routeLimitOk(edit.roadRouteLimit)} /></Row>")

p.replace_once("docs/MASTER_PLAN.md", "| **My ranking** |", "| **Road route** | Customer app, order page while the order is On my way: the map line and the arrival time follow the roads (Google Routes API, plan line 306), refreshed when the Vendor has moved about 200 m or a minute has passed. Needs the Master's switch **Show road route on order page** (Country settings, off by default) and a **Road route limit per day** per person. The Customer's position is sent only to ask for the route and is never stored. When it is off or not available, the straight line and the rough estimate stay (migration 0077, patches 271-272). Named 2026-12-17 (the user answered go) |\n| **My ranking** |")
p.replace_once("docs/MASTER_PLAN.md", "Not built: a road route (needs a paid routing service).", "A road route (patches 271-272, migration 0077) follows the roads once the Master switches Show road route on order page on for a Country and the Google key is set; otherwise the straight line stays.")
S = "docs/STATUS.md"
p.replace_once(S, "Next step: road route on the order page, then on-time and acceptance rates in the score, then a Sponsored Home row.", "Road route (patches 271-272, migration 0077 applied to TEST 2026-12-17): the Customer's order page shows the road line and road arrival time while the Vendor is On my way; the Master switches Show road route on order page and sets a Road route limit per day per Country (off by default); the Edge Function route-eta (supabase/functions/route-eta, NOT deployed yet) asks Google's Routes API with the secret GOOGLE_ROUTES_API_KEY; nothing about positions is stored. Without the switch or the key the straight line stays. Known gaps: never run against real Google or on a phone; the route is for driving; the Customer's position is read once per screen visit. Next step: on-time and acceptance rates in the score, then a Sponsored Home row.")
p.replace_once(S, "- ETA is a straight line at 25 km/h, not a route. Customers see distance and a rough time, not a map line.", "- ETA is a straight line at 25 km/h unless the Master has switched Show road route on order page on and the Google key is set (then the road route and road time are shown).")
p.replace_once(S, "A road route needs a paid routing service and is not built. Not verified on a phone.", "A road route is built (patches 271-272) and used when switched on and set up. Not verified on a phone.")
p.replace_once(S, "Not done: road route on the order page, saved payment cards (Release 2).", "Not done: saved payment cards (Release 2).")
p.replace_once("docs/TEST_CHECKLIST.md", "96. [ ] My ranking", "97. [ ] Road route (needs your steps: turn on Google Routes API, make a key limited to it, store it as the Supabase secret GOOGLE_ROUTES_API_KEY, deploy the function route-eta; never paste the key in chat): website, Country settings, Thailand: switch Show road route on order page on, limit 200, Save basics. Phone: a Customer with an order that the Vendor has set On my way, open the order: the map line follows the roads (not straight), the card shows the road distance and minutes with the note that it follows the roads. Move the Vendor about 300 m: the line and time update within a minute. Switch it off on the website: the straight line and the rough estimate come back. Set the limit to 1: after one request the straight line is used. Thai text: no cut-off words.\n96. [ ] My ranking")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-17  Road route: the order page follows the roads with a road arrival time while the Vendor is On my way, with a Master switch and daily limit per Country\n")
p.apply()
