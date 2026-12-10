# lelelolo — live status

Last updated: 2026-12-10
Current version: 0.0.2

Read together with docs/MASTER_PLAN.md (the full design). Update this file at the end of every
phase or work session. Build phases below (0-6) are build steps, not the marketing "Releases" in the plan.

## Current position
- Build phases 0-4 are built (see table). Phase 4 is NOT yet released: it goes out as version 0.0.2 on the next major push.
- Next build phase: **Phase 3b — connect the vendor shop (profile, categories, offers, hours) to Supabase**, because today a vendor's shop lives only on the phone, so an order cannot be placed end to end without seeding a vendor by SQL. Then Phase 5 (Request now, live tracking, proof photo upload).
- Phase 4 decisions: payment is only recorded (cash, bank transfer or PromptPay, no gateway); a customer may chat before ordering; slots are 30 minutes, default service length 60 minutes. Orders can only be created through the database function place_order, which computes the price on the server.
- Latest work (2026-12-10): session memory system (CLAUDE.md, this file, SessionStart hook, docs:check, pointer files); master plan re-uploaded to the claude.ai Project doc and marked synced.

## Build phases
| Phase | What | Status |
|---|---|---|
| 0 | Monorepo, design tokens, shared types and rules, slide toggle, empty apps | Done, tests pass |
| 1 | Supabase schema with row-level security, 27 security tests; PostGIS search functions (0002) | Schema done and tested; PostGIS file written but not run |
| 2 | Look Around: search, filters, live counts, sorting, clustering; Map and Grid screens (sample data) | Done; screens never run on a phone |
| 3 | Vendor app: phone-code sign-in, profile with required photo, catalog, weekly hours, online switch with approval and auto-offline | Done; screens never run on a phone; "send for approval" is local only |
| 4 | Orders, time-slot booking, price lock, chat (4a database and rules, 4b order screens, 4c chat) | Built and tested in an in-process database (59 security tests); screens typecheck but never ran on a phone; nothing run against a live Supabase project |
| 5 | Request now, live tracking, proof of delivery | Not started |
| 6 | Website: Master admin, franchise dashboard, rewards, affiliates | Not started |

## Phase 4 known gaps
- Vendor shop, categories, offers and hours are not synced to Supabase yet (Phase 3b). A test vendor must be seeded by SQL: a franchise (not master), categories, a vendor with approved, published and online all true, a location, a schedule, and offers.
- No proof-photo upload, so "Mark as done" stays blocked in the app (Phase 5). No chat photos (the column exists, no screen or storage bucket).
- No payment gateway or paid status; no expiry for unanswered requests; no cap on active orders.
- A vendor with no weekly hours cannot be booked for a time (an order with no time is still possible).
- Vendors can still set the proof photo count themselves until Phase 5 ties it to real uploads.
- Not stress-tested: two customers booking the same slot at the same moment (a database lock guards it, covered by a sequential test only).

## Not yet verified
Anything on a real phone, the new order functions and realtime chat against a live Supabase project, the PostGIS functions, the real SMS provider, any connection to a live Supabase project.

## Blockers / inputs still needed from the user
Keys for the Supabase TEST project, Google Maps and the SMS provider (go in .env, never production).

## Open decisions (do not build around these until the user decides)
- Driver app: inside vendor app, standalone later, or separate from the start. Recommendation: option 2 (driver mode in vendor app first, standalone later). Nothing driver-specific is built yet.
- Repo layout: one monorepo vs one repo per app. Recommendation: keep one monorepo. Until decided: all work happens in ~/Desktop/lelelolo.

## Known gaps in the setup (checked 2026-12-10)
- No .git directory exists inside ~/Desktop/lelelolo. The GitHub repo cygnusorbit/lelelolo is public but has no branches or commits (empty). Before the first push: git init, add the remote, review `git status`, commit. Update the readme.txt changelog first.
- Start Claude Code sessions in ~/Desktop/lelelolo (the repo root). The SessionStart hook only runs from there or from the three placeholder folders; CLAUDE.md alone loads from subfolders.

## Docs workflow
- Master copy: docs/MASTER_PLAN.md. claude.ai Project doc design/nearby-services-marketplace-design.md is a copy.
- Changelog lives in readme.txt and must be updated before every git push. Version 0.0.1 was released on 2026-12-10 (all earlier work is 0.0.0). Versions change ONLY on major pushes: `python3 scripts/update_version.py "message" X.Y.Z`. Small changes: `python3 scripts/update_version.py "message" --minor` (no bump, no tag; logged under "== Unreleased ==" until the next major push).
