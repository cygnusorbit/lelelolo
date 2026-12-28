"""Patch 292 - readme.txt: refresh the top part (layout, setup, trying it) so it matches the code today: packages/i18n listed, migrations 0001 to 0108,
the website's port 3001, the Translation service step, and "switch on" instead of "check" (project rule 4: toggles, not check marks).
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-28_292_refresh_readme_top.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch('292_refresh_readme_top')
R = 'readme.txt'
p.replace_once(R,
 "  packages/db-tests  Security tests for the Supabase schema (run in an in-process Postgres)\n  supabase/migrations  SQL migrations. 0002 needs PostGIS (not covered by automated tests)\n",
 "  packages/i18n      Languages and the apps' wording (language list, translator, phone-language rules; English and Thai stay built in)\n"
 "  packages/db-tests  Security tests for the Supabase schema (run in an in-process Postgres)\n"
 "  supabase/migrations  SQL migrations, 0001 to 0108. 0002 needs PostGIS (not covered by automated tests)\n"
 "  supabase/functions   Edge Functions (send-push, translate-messages, translate-app-wording, translate-text) and _shared helpers\n")
p.replace_once(R,
 "  npm test\n  npm --workspace @lelelolo/customer run dev\n  npm --workspace @lelelolo/web run dev        (website; copy apps/web/.env.example to apps/web/.env.local first)\n",
 "  npm test                  (takes several minutes: the database tests build a whole database in memory)\n"
 "  npm --workspace @lelelolo/customer run dev\n"
 "  npm --workspace @lelelolo/web run dev        (website at http://localhost:3001; copy apps/web/.env.example to apps/web/.env.local first)\n")
p.replace_once(R,
 "  1. Run supabase/migrations 0001 to 0007 in order (0002 needs PostGIS).\n",
 "  1. Run supabase/migrations in number order, 0001 to 0108 (0002 needs PostGIS). Migration 0106 drops the old Thai columns and is applied only when you decide.\n"
 "     supabase/setup/all_migrations.sql is built by scripts/build-supabase-setup.sh and may be out of date: rebuild it after new migrations.\n")
p.replace_once(R,
 "Categories -> check \"Request now\" on urgent services;",
 "Categories -> switch on \"Request now\" for urgent services;")
p.replace_once(R,
 "otherwise schedule it yourself (every minute, for example 20).\n",
 "otherwise schedule it yourself (every minute, for example 20).\n"
 "  6. Translations: on the website open Look and feel > Translation service, choose Claude or OpenAI and paste its key yourself (never in chat or in a file), then use Translate all on Message templates and App wording. Without a saved key the old Supabase secret ANTHROPIC_API_KEY still works for Claude.\n")
p.apply()
