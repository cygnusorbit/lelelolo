"""Patch 252: docs for the smart form fields (phases 1 and 2)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("252_docs_smart_fields")
p.replace_once("docs/STATUS.md", "Next step: smart form fields, then the discount price (migration 0073).",
 "Smart form fields (patches 250-251): TextField and the website Field take a kind (money, integer, percent, phone, email, name, url, code, password) that sets the keyboard, autofill, typing clean-up and a check when the person leaves the field; 89 fields use it. Left as they were: ranking and dispatch decimals, voucher price, dates, country phone code, codes (some are lower case). Next step: linked checks (price and date pairs), then the discount price (migration 0073).")
p.replace_once("docs/TEST_CHECKLIST.md", "89. [ ] Money and time follow the Country", """90. [ ] Smart fields (after a new build): Vendor, Catalog, add a service: the price field opens the decimal keyboard, letters cannot be typed, a third decimal is dropped (Thailand), and a bad amount shows a red message only after you leave the field. Phone fields open the phone pad; the support email field shows a message for "a@b" and lower-cases "Me@Example.com" when you leave it. The website Login phone field and Admin, Affiliates percent fields refuse letters.
89. [ ] Money and time follow the Country""")
p.replace_once("readme.txt", "  2026-12-16  Money and time follow the Country:", "  2026-12-16  Smart form fields: phone, email, name, web address, money, whole number and percent fields set their keyboard, clean typing and check on leaving the field\n  2026-12-16  Money and time follow the Country:")
p.apply()
