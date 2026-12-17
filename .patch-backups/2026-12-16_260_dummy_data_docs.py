"""Patch 260: docs for the dummy data scripts (run on TEST 2026-12-16)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("260_dummy_data_docs")
p.replace_once("docs/STATUS.md", "Next step: dummy data in more than one currency.", "Dummy data (run on TEST 2026-12-16, supabase/setup/dummy_data.sql; remove with dummy_data_remove.sql): Countries Vietnam (VND) and Japan (JPY) with a Hanoi and a Tokyo territory, plus Bangkok; per Country 4 approved Vendors with 2 offers each and 2 Customers (no password, @dummy.lelelolo.test, ids start dddddddd-); each Country has a live discount, one with an end day, and an expired one. Next step: Country banner and Offer cards (names to confirm).")
p.replace_once("docs/TEST_CHECKLIST.md", "92. [ ] Discount price:", "93. [ ] Dummy data (TEST): the vendor list near Hanoi shows prices like 150,000 VND and near Tokyo like 3,000 JPY (no decimals) and near Bangkok like 350 THB. A Vendor 3 offer (expired discount) shows the Normal price only; Vendor 1 and 2 first offers show the Discount price.\n92. [ ] Discount price:")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Dummy data for testing: Vietnam and Japan Countries, Hanoi and Tokyo territories, Vendors, Customers and offers in baht, dong and yen (scripts in supabase/setup)\n")
p.apply()
