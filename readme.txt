LELELOLO - nearby services marketplace
======================================
Version: 0.0.3
Design doc: docs/MASTER_PLAN.md (master copy; the claude.ai Project doc design/nearby-services-marketplace-design.md is a synced copy)
Live status: docs/STATUS.md. Claude Code loads CLAUDE.md + both docs automatically each session. Check with: npm run docs:check
Stack: Expo (customer + vendor apps), Supabase (Postgres, RLS), Next.js website (admin and franchise dashboard), TypeScript monorepo (npm workspaces + Turborepo).

LAYOUT
  apps/customer      Customer app (Expo Router)
  apps/vendor        Vendor/partner app, driver mode lives here later (Expo Router)
  apps/web           Website (Next.js): sign-in, franchise dashboard, Master admin (needs apps/web/.env.local)
  packages/tokens    Design tokens (colours, spacing, fonts). Never hard-code these elsewhere.
  packages/types     Zod schemas + pure business rules (order state machine, privacy rounding, availability, rewards)
  packages/ui        Shared components (ToggleSwitch replaces check marks everywhere, Button)
  packages/vendor-core Vendor rules: phone, money, schedule, publish checks, shop state reducer
  packages/supabase  Supabase client factory and phone-code sign-in (needs your TEST project keys in .env)
  packages/discovery Look Around logic: search, filters, category counts, sorting, pin clustering
  packages/db-tests  Security tests for the Supabase schema (run in an in-process Postgres)
  supabase/migrations  SQL migrations. 0002 needs PostGIS (not covered by automated tests)

SETUP
  cp .env.example .env     (fill the TEST Supabase project values, never production)
  npm install
  npm run typecheck
  npm test
  npm --workspace @lelelolo/customer run dev
  npm --workspace @lelelolo/web run dev        (website; copy apps/web/.env.example to apps/web/.env.local first)

TRYING IT AGAINST SUPABASE (TEST project only)
  1. Run supabase/migrations 0001 to 0007 in order (0002 needs PostGIS).
  2. Insert one franchise (is_master false, for example "Bangkok") and, after signing in once with your phone, set your own profile to role 'master' in the SQL editor.
  3. On the website: Franchises and staff -> add franchise staff; Categories -> check "Request now" on urgent services; Rewards -> Set up coins, then add rules.
  4. In the vendor app: fill the shop and press "Send for approval"; approve it on the website (franchise dashboard).
  5. Idle providers are set offline by function app.expire_idle_vendors(minutes). Migration 0006 schedules it with pg_cron if the extension exists; otherwise schedule it yourself (every minute, for example 20).

RULES
  - Toggle-slide buttons, not check marks.
  - No colours/spacing/fonts outside packages/tokens.
  - Update this changelog BEFORE every git push.

CHANGELOG
  == 0.0.3 (released 2026-12-10) ==
  2026-12-10  Phase 3b: vendor shop, category, offers and weekly hours sync to Supabase (migration 0005): approval states, one-call save, shop photo bucket, first categories seeded; vendor app autosaves and shows approval.
  2026-12-10  Phase 5: Request now (offers with price and arrival time, radius widens, 10 minute expiry), live tracking between "On my way" and "Arrived", proof/before/after order photos counted by the database, chat photos, idle-provider expiry (migration 0006); customer and vendor screens; 22 more database tests.
  2026-12-10  Phase 6: website apps/web (sign-in, franchise dashboard with provider approval, Master admin for franchises and staff, categories, reward rules, fee plans, affiliates); migration 0007 (coin rewards, affiliates with approval, pending/approved/paid commissions, dashboard numbers); 14 more database tests.
  2026-12-10  Fixes found in review: live categories now keep the Request now flag; camera cancel no longer opens the gallery; vendor app.json now declares the location plugin; one shared money parser in packages/types.
  2026-12-10  Phase 3b, 5, 6: shop sync, Request now, tracking, photos, website
  == 0.0.2 (released 2026-12-10) ==
  2026-12-10  Phase 4: orders with server-computed locked price, time-slot booking (no double booking), extra charges the customer approves, chat; customer and vendor order screens; phone sign-in for both apps; sign-up profile trigger; tenant-isolation hardening (migrations 0003, 0004); 59 database security tests.
  2026-12-10  add minor push mode and release rules
  2026-12-10  Phase 4: orders, booking, price lock, chat
  == 0.0.1 (released 2026-12-10) ==
  2026-12-10  Version numbering started: the next push is 0.0.1; everything before it is 0.0.0.
  2026-12-10  lelelolo is Born
  == 0.0.0 (everything before the first push) ==
  2026-12-10  Phase 0: monorepo skeleton, tokens, types (order rules, privacy rounding, availability, rewards), ui ToggleSwitch, empty customer and vendor Expo apps.
  2026-12-10  Phase 1: Supabase schema 0001 with row-level security; 0002 PostGIS search (unverified); 27 security tests.
  2026-12-10  Phase 2: packages/discovery (search, filters, live category counts, sorting, clustering, min-reviews rule); customer Look Around screen with Map/Grid, slide-toggle filters, bottom card (seed data).
  2026-12-10  Phase 3: packages/vendor-core (phone to E.164, baht entry, weekly schedule, publish checks, approval/online/auto-offline reducer), packages/supabase (phone code sign-in, config), vendor app screens (sign-in, profile with required photo, catalog, weekly hours, online toggle). Size tokens added; no raw sizes in screens.
  2026-12-10  Session memory system: CLAUDE.md (rules + imports of docs/STATUS.md and docs/MASTER_PLAN.md), SessionStart hook (.claude/hooks/session-start.sh), scripts/check-docs.py (npm run docs:check), pointer CLAUDE.md files in the three placeholder folders.
  2026-12-10  Docs sync: docs/MASTER_PLAN.md uploaded to the claude.ai Project doc and marked synced (docs/.master-plan.synced); docs/STATUS.md known-gaps updated (no local .git yet, GitHub repo is empty, start sessions in the repo root).
  2026-12-10  Version 0.0.1 shown in readme.txt (all package.json and app.json files already use 0.0.1; 0.0.01 is not valid semver).
