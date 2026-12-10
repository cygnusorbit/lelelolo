#!/usr/bin/env python3
"""
Patch 2026-12-10_11_test-project-setup-files
Adds what is needed to try the apps against a Supabase TEST project: a script that joins migrations 0001-0007 into one
paste-able SQL file, a seed file (one Bangkok franchise + how to make yourself master), and the phone test checklist.

Run: python3 ~/Desktop/lelelolo/.patch-backups/2026-12-10_11_test-project-setup-files.py   (other location: LELELOLO_ROOT=/path python3 <file>)
Safe: new files are never overwritten, nothing is written unless every check passes, re-running after success does nothing.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("2026-12-10_11_test-project-setup-files")

p.create("scripts/build-supabase-setup.sh", r'''#!/usr/bin/env bash
# Joins supabase/migrations/*.sql (in order) into supabase/setup/all_migrations.sql so it can be pasted once into the
# Supabase TEST project's SQL editor. Run from the repo root: bash scripts/build-supabase-setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."
out="supabase/setup/all_migrations.sql"
mkdir -p supabase/setup
: > "$out"
count=0
for f in $(ls supabase/migrations/*.sql | sort); do
  printf -- '\n-- ===== %s =====\n' "$(basename "$f")" >> "$out"
  cat "$f" >> "$out"
  count=$((count + 1))
done
if [ "$count" -lt 7 ]; then
  echo "ABORT: expected at least 7 migrations, found $count" >&2
  rm -f "$out"
  exit 1
fi
echo "OK: $count migrations -> $out ($(wc -c < "$out") bytes)"
''')

p.create("supabase/seed/test_seed.sql", r'''-- Run ONCE in the Supabase TEST project, AFTER all_migrations.sql and BEFORE anyone signs in.
-- (New sign-ups are put into the first non-master franchise, so it must exist first.)
insert into franchises (name, plan, is_master)
select 'Bangkok', 'standard', false
where not exists (select 1 from franchises where not is_master);

-- Make yourself master AFTER you have signed in once on the website (/login) with your test phone number.
-- Replace 66811111111 with that number written without the plus sign, then run this one statement:
--
--   update profiles set role = 'master', franchise_id = null where phone = '66811111111';
--
-- (If it updates 0 rows, the phone is stored in another form: run  select id, phone, role from profiles;  and use the id.)
''')

p.create("docs/TEST_CHECKLIST.md", r'''# Phone test checklist (Supabase TEST project)

Setup: Supabase TEST project with PostGIS, `supabase/setup/all_migrations.sql` run, `supabase/seed/test_seed.sql` run.
Auth > Providers > Phone enabled, and Test phone numbers set, for example `66811111111=111111,66822222222=222222,66833333333=333333`
(master / vendor / customer). Put the project URL and anon key in `.env` for each app and in `apps/web/.env.local`.

Mark each step PASS or FAIL. For a FAIL, copy the exact error text or take a screenshot.

## A. Master and website (browser)
1. [ ] `/login` sign in with the master test number and code. (Then run the "make yourself master" SQL and reload.)
2. [ ] `/admin/categories`: Plumbing and Electrician show "Request now" switched on.
3. [ ] `/admin/rewards`: set up Coins, add a rule for `order_done` for customer and vendor.
4. [ ] `/admin/franchises`: the Bangkok franchise is listed.

## B. Vendor app (iPhone)
5. [ ] Sign in with the vendor test number and code.
6. [ ] Fill shop name, a profile photo, one category (Plumbing), one offer with a price, weekly hours.
7. [ ] "Send for approval" shows the status Pending.
8. [ ] Website `/admin` (or `/franchise`): approve the vendor. The app shows Approved within a minute.
9. [ ] Switch Online on (toggle).

## C. Customer app (Simulator)
10. [ ] Sign in with the customer test number and code.
11. [ ] Look Around shows the vendor (Map and Grid).
12. [ ] Open the shop, place an order. The price equals the offer price.
13. [ ] Vendor app: the order appears; accept it.
14. [ ] Chat both ways; send a photo from each side.

## D. Request now
15. [ ] Customer: Request now > Plumbing > budget > send.
16. [ ] Vendor: Requests near me shows it with a rounded area only and a countdown; send an offer (price, minutes).
17. [ ] Customer sees the offer and chooses it; an accepted order is created at that price.

## E. Tracking, photos, done
18. [ ] Vendor: On my way. Customer sees the vendor pin and an arrival time.
19. [ ] Vendor: Arrived. Pin disappears on the customer's side.
20. [ ] Vendor: add a proof photo. Done is refused before the photo and allowed after it.
21. [ ] Both users receive coins (check the website rewards or the database ledger).

## F. Idle and safety
22. [ ] Leave the vendor app closed for the idle limit: the vendor goes offline.
23. [ ] The customer never sees the vendor's live location outside On my way to Arrived.
''')

p.apply()
