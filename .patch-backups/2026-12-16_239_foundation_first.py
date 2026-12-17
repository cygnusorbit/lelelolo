"""Patch 239 (docs only): currency, language, time zone and the other basics belong to the Country and are built first, in Release 1."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("239_foundation_first")
PLAN = "docs/MASTER_PLAN.md"

p.replace_once(PLAN, "Last updated 2026-12-10 (", "Last updated 2026-12-16 (Foundation first: Country basics moved into Release 1; ")

p.replace_once(PLAN, "Currency is stored only: prices still use baht until Release 6",
 "Currency, language and time zone are base settings of the Country: every price, date and label reads them (decided 2026-12-16 by the user; see Release 1, Foundation). Status: stored today, not yet read by the apps, which still show baht")

p.replace_once(PLAN, "- **Tenant:** every business table carries",
 "- **Country:** the root of the basic settings: currency, default language, time zone, phone code, date format and distance unit. A franchise (territory) belongs to one Country. Prices, orders, fees and coin rates carry a currency code, and an amount is stored in the smallest unit of that currency.\n- **Tenant:** every business table carries")

p.replace_once(PLAN, "### Release 1: Free public beta (Bangkok, Thai and English)\n**Beta rules**",
 '''### Release 1: Free public beta (Bangkok, Thai and English)
**Foundation (decided 2026-12-16 by the user: built first, before anything else reads it)**
- The Country is the root of the basic settings. For each Country the Master sets the currency, the default language, the time zone, the phone code, the date format and the distance unit. A territory uses its Country's values; only the time zone can be overridden per territory. Thailand is the first Country (THB, Thai, Asia/Bangkok, +66, kilometres).
- The apps and the website read these through one shared helper. No screen writes a currency symbol, the word baht or a time zone in code.
- Prices: each offer saves its currency and each order saves the currency it was placed in. Nothing is converted. A Vendor's currency is the one of their Country, shown read-only next to the price fields. The Master cannot change a Country's currency once a Vendor in it has an offer.
- Launching in Bangkok in Thai and English is the first rollout, not a limit of the design. Opening another Country is a Master setting plus a legal check (Release 6).
- The names of this page and its fields wait for the user's OK (section 14).

**Beta rules**''')

p.replace_once(PLAN, "A **token liability report** shows the baht value of unspent tokens by type and franchise.",
 "A **token liability report** shows the value of unspent tokens, in each Country's currency, by type and franchise.")

p.replace_once(PLAN, "- More languages, currencies, payment methods and countries, with the law checked for each country.",
 "- Opening more Countries: the Master adds a Country (its currency, language and time zone are already built in Release 1) with its payment methods and languages, and the law is checked for each country.")

p.replace_once(PLAN, "\n\n## 11. My calls (please check)",
 "\n- Currency, language, time zone and the other basic settings belong to the Country and are built first, in Release 1 (decided 2026-12-16 by the user).\n\n## 11. My calls (please check)")

p.replace_once(PLAN, "\n\n## 15. Build status (2026-12-10)",
 '''
- **Names for the base settings (proposed 2026-12-16, waiting for the user's OK).** The Master page that holds a Country's basics (proposed "Country settings"; today it is "Countries") and the field labels Time zone, Currency, Phone code, Date format and Distance unit (Language and Country are already in the Names table). Also proposed for the Vendor's two price fields: Normal price and Discount price. Until the user answers, no screen uses them.

## 15. Build status (2026-12-10)''')

p.replace_once("docs/STATUS.md", "## Current position\n",
 "## Current position\n- Foundation first (2026-12-16, plan change, docs only): currency, language, time zone and the other basics belong to the Country and are built first, in Release 1 (see MASTER_PLAN Release 1, Foundation). Not built yet: the apps still show baht and Bangkok time. Next step: the Country basics (migration 0072), then one money helper, then the smart form fields. Names for the new page and fields wait for the user's OK (MASTER_PLAN section 14).\n")

p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n",
 "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Plan (docs only): Country basics (currency, language, time zone) move to a Foundation step in Release 1\n")

p.apply()
