#!/usr/bin/env python3
"""
Patch 2026-12-10_06_phase4-docs
Docs for Phase 4: STATUS.md, MASTER_PLAN.md section 15, .gitignore (__pycache__), readme.txt changelog.

Run: python3 ~/Desktop/lelelolo/.patch-backups/2026-12-10_06_phase4-docs.py
Safe: each target must be found EXACTLY once, files are backed up first, all-or-nothing, re-run does nothing.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("2026-12-10_06_phase4-docs")

ROW_OLD = "| 4 | Orders, time-slot booking, price lock, chat | Not started |"
ROW_NEW = ("| 4 | Orders, time-slot booking, price lock, chat (4a database and rules, 4b order screens, 4c chat) | "
           "Built and tested in an in-process database (59 security tests); screens typecheck but never ran on a phone; "
           "nothing run against a live Supabase project |")

p.replace_once("docs/STATUS.md", ROW_OLD, ROW_NEW)
p.replace_once("docs/MASTER_PLAN.md", ROW_OLD, ROW_NEW)

p.replace_once("docs/STATUS.md",
"""- Build phases 0-3 are done (see table). Next build phase: **Phase 4 — Orders, time-slot booking, price lock, chat**.
- Per working rule 14, the next step is: present the Phase 4 plan + recommendation, then WAIT for the user's approval before patching.
""",
"""- Build phases 0-4 are built (see table). Phase 4 is NOT yet released: it goes out as version 0.0.2 on the next major push.
- Next build phase: **Phase 3b — connect the vendor shop (profile, categories, offers, hours) to Supabase**, because today a vendor's shop lives only on the phone, so an order cannot be placed end to end without seeding a vendor by SQL. Then Phase 5 (Request now, live tracking, proof photo upload).
- Phase 4 decisions: payment is only recorded (cash, bank transfer or PromptPay, no gateway); a customer may chat before ordering; slots are 30 minutes, default service length 60 minutes. Orders can only be created through the database function place_order, which computes the price on the server.
""")

p.replace_once("docs/STATUS.md",
"## Not yet verified\nAnything on a real phone,",
"""## Phase 4 known gaps
- Vendor shop, categories, offers and hours are not synced to Supabase yet (Phase 3b). A test vendor must be seeded by SQL: a franchise (not master), categories, a vendor with approved, published and online all true, a location, a schedule, and offers.
- No proof-photo upload, so "Mark as done" stays blocked in the app (Phase 5). No chat photos (the column exists, no screen or storage bucket).
- No payment gateway or paid status; no expiry for unanswered requests; no cap on active orders.
- A vendor with no weekly hours cannot be booked for a time (an order with no time is still possible).
- Vendors can still set the proof photo count themselves until Phase 5 ties it to real uploads.
- Not stress-tested: two customers booking the same slot at the same moment (a database lock guards it, covered by a sequential test only).

## Not yet verified
Anything on a real phone, the new order functions and realtime chat against a live Supabase project,""")

p.replace_once("docs/MASTER_PLAN.md",
"Not yet verified: anything on a real phone, the PostGIS functions,",
"""Phase 4 notes: orders are created only by the database function `place_order` (the app sends offer ids and quantities, never a price); the price is locked at creation; booking slots cannot overlap per vendor; extra charges need the customer's approval; chat is limited to the two people in an order or a pre-order conversation. Migrations `0003` (orders, booking, chat) and `0004` (sign-up profiles, tenant-isolation hardening). The vendor shop is not yet synced to Supabase (next: Phase 3b).

Not yet verified: anything on a real phone, the PostGIS functions,""")

p.replace_once(".gitignore", ".patch-backups/_originals/\n", ".patch-backups/_originals/\n__pycache__/\n")

p.replace_once("readme.txt",
"  == Unreleased (goes into the next major push) ==\n",
"""  == Unreleased (goes into the next major push) ==
  2026-12-10  Phase 4: orders with server-computed locked price, time-slot booking (no double booking), extra charges the customer approves, chat; customer and vendor order screens; phone sign-in for both apps; sign-up profile trigger; tenant-isolation hardening (migrations 0003, 0004); 59 database security tests.
""")

p.apply()
