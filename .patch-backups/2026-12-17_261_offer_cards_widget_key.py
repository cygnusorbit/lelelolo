"""Patch 261: the Home widget key offer_cards (migration 0074, db test offerCards.test.ts, harness and account test were edited with it).
The key joins the shared list so the website editor and the app know it; the app draws nothing for it until the Offer cards row is built (phase 2)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("261_offer_cards_widget_key")
p.replace_once("packages/types/src/appearance.ts", "'services', 'promos', 'notification_prompt', 'request_now'", "'services', 'promos', 'offer_cards', 'notification_prompt', 'request_now'")
p.replace_once("apps/web/src/components/WidgetEditor.tsx", "  notification_prompt: { name: 'Notification prompt',", "  offer_cards: { name: 'Offer cards', help: 'A row of services with a live Discount price near the customer; the Country settings page has its switch and limit' },\n  notification_prompt: { name: 'Notification prompt',")
p.replace_once("apps/customer/src/home/CustomerWidgets.tsx", "    case 'promos': return <Promos data={data} />;\n", "    case 'promos': return <Promos data={data} />;\n    case 'offer_cards': return null; // the row itself comes in the next phase\n")
p.apply()
