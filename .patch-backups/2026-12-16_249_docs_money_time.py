"""Patch 249: docs follow the code: the apps and the website now read the Country settings (plan line 81, STATUS, checklist, changelog)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("249_docs_money_time")
p.replace_once("docs/MASTER_PLAN.md", "Status: stored today, not yet read by the apps, which still show baht", "Status: read by the apps and the website (one formatter for money, time and distance; the map centre and its \"central Bangkok\" text are still fixed, see STATUS)")
p.replace_once("docs/STATUS.md", "The apps do not read it yet: next step is one money and time helper, then the smart form fields.",
 "Patches 242-248: the apps and the website read it (one formatter in packages/types money.ts and countrySettings.ts: currency sign and decimals per currency, time zone, miles or kilometres; amount labels say the currency; no baht or Bangkok time left in code). Known gaps: the default map centre and the text \"showing central Bangkok\" are still fixed; date format is stored but not read yet; Look Around price steps are fixed numbers; Driver and Affiliate / Reseller have no screen showing money. Next step: smart form fields, then the discount price (migration 0073).")
p.replace_once("docs/TEST_CHECKLIST.md", "88. [ ] Website, Admin, Country settings", """89. [ ] Money and time follow the Country (after a new build): in the customer and vendor apps and the website, every amount shows the Country's currency sign (Thailand: ฿). Change Thailand's currency is refused while vendors have offers, so test with a second Country (for example Vietnam with VND, no decimals) and a Vendor and Customer in a territory of that Country: prices, wallet, order totals and the Vendor price fields show that currency and field labels say it. Pro "until" dates on the website end at midnight of the territory's time zone. A Country with Miles shows distances in mi.
88. [ ] Website, Admin, Country settings""")
p.replace_once("readme.txt", "  2026-12-16  Country settings (migration 0072):", "  2026-12-16  Money and time follow the Country: one formatter reads currency, time zone and distance unit; no baht or Bangkok time left in code\n  2026-12-16  Country settings (migration 0072):")
p.apply()
