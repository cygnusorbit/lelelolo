# lelelolo — live status

Last updated: 2026-12-10

Read together with docs/MASTER_PLAN.md (the full design). Update this file at the end of every
phase or work session. Build phases below (0-6) are build steps, not the marketing "Releases" in the plan.

## Current position
- Build phases 0-3 are done (see table). Next build phase: **Phase 4 — Orders, time-slot booking, price lock, chat**.
- Per working rule 14, the next step is: present the Phase 4 plan + recommendation, then WAIT for the user's approval before patching.
- Latest work (2026-12-10): session memory system (CLAUDE.md, this file, SessionStart hook, docs:check, pointer files).

## Build phases
| Phase | What | Status |
|---|---|---|
| 0 | Monorepo, design tokens, shared types and rules, slide toggle, empty apps | Done, tests pass |
| 1 | Supabase schema with row-level security, 27 security tests; PostGIS search functions (0002) | Schema done and tested; PostGIS file written but not run |
| 2 | Look Around: search, filters, live counts, sorting, clustering; Map and Grid screens (sample data) | Done; screens never run on a phone |
| 3 | Vendor app: phone-code sign-in, profile with required photo, catalog, weekly hours, online switch with approval and auto-offline | Done; screens never run on a phone; "send for approval" is local only |
| 4 | Orders, time-slot booking, price lock, chat | Not started |
| 5 | Request now, live tracking, proof of delivery | Not started |
| 6 | Website: Master admin, franchise dashboard, rewards, affiliates | Not started |

## Not yet verified
Anything on a real phone, the PostGIS functions, the real SMS provider, any connection to a live Supabase project.

## Blockers / inputs still needed from the user
Keys for the Supabase TEST project, Google Maps and the SMS provider (go in .env, never production).

## Open decisions (do not build around these until the user decides)
- Driver app: inside vendor app, standalone later, or separate from the start. Recommendation: option 2 (driver mode in vendor app first, standalone later). Nothing driver-specific is built yet.
- Repo layout: one monorepo vs one repo per app. Recommendation: keep one monorepo. Until decided: all work happens in ~/Desktop/lelelolo.

## Known gaps in the setup (checked 2026-12-10)
- No .git directory was found inside ~/Desktop/lelelolo when this memory system was installed, although GitHub is cygnusorbit/lelelolo. Confirm git is initialised and the remote is set before the first push.
- `npm run docs:check` warns until docs/MASTER_PLAN.md has been re-uploaded to the claude.ai Project doc and `python3 scripts/check-docs.py --mark-synced` has been run.

## Docs workflow
- Master copy: docs/MASTER_PLAN.md. claude.ai Project doc design/nearby-services-marketplace-design.md is a copy.
- Changelog lives in readme.txt and must be updated before every git push.
