# lelelolo — project memory (auto-loaded every Claude Code session)

This file is read at the start of EVERY session. The two files imported at the bottom
are the master plan and the live status. They already answer most questions.

## Session start protocol (mandatory)
1. Treat docs/MASTER_PLAN.md and docs/STATUS.md as already-answered questions.
2. Your FIRST reply must begin with one line: "Loaded plan. Current phase: <phase>. Next step: <step>"
   taken from docs/STATUS.md. If you cannot fill it in, say the docs did not load and read them
   with the Read tool before doing anything else.
3. Never ask the user something the docs answer. Ask only about (a) "Open decisions" in
   docs/STATUS.md / MASTER_PLAN section 14, or (b) something that is truly missing from both docs.
4. If a hook printed "[docs-check] WARN" lines at session start, tell the user in your first reply.

## Project facts
- Product: nearby solo-vendor marketplace (map-first "Look Around"), launching in Bangkok first. Full detail in the plan.
- Code: ONE monorepo at ~/Desktop/lelelolo (npm workspaces + Turborepo). Apps: apps/customer, apps/vendor.
  Packages: tokens, types, ui, discovery, vendor-core, supabase, db-tests. SQL: supabase/migrations.
- ~/Desktop/lelelolo-customer, -vendor, -driver are unused placeholders (pointer files only).
- GitHub: https://github.com/cygnusorbit/lelelolo  ·  Dev test site: coming soon.
- Commands: npm install · npm run typecheck · npm test · npm run docs:check
- Release: MAJOR push = `python3 scripts/update_version.py "message" X.Y.Z` (bumps every version, tags, pushes).
  SMALL change = `python3 scripts/update_version.py "message" --minor` (commit + push, no version bump, no tag).
  Add `--dry-run` to preview. Run these in the user's own Terminal (a cloud session cannot push to GitHub).

## Working rules (from the user's Project instructions; follow all of them)
1. Supply in-place Python safe-patches (`cat << 'EOF' | python3`) using str.replace or re.sub.
2. Keep cross-browser compatibility (Chrome, Safari, Firefox, Edge).
3. Multi-phase tasks: give the plan and your best recommendation first, then WAIT for approval before patching.
4. Always use a Toggle-Slide button, never a check mark button.
5. Save every patch in ~/Desktop/lelelolo/.patch-backups/ so the user can run it with python3.
6. ALWAYS remind the user to update the changelog in readme.txt before pushing to git. Add new entries under the topmost version heading in the CHANGELOG (0.0.1 = the next push; everything before the first push is 0.0.0). Versions change ONLY on major pushes (the user decides which push is major); small changes use `--minor` and are logged under "== Unreleased ==" in the changelog. Never bump versions on your own.
7. Every piece of code, command and patch goes in its own fenced code block with a language tag. A full patch is ONE block, never split. Explanations stay outside the block.
8. Before any patch: read the actual files first and quote the exact lines being changed. Never assume file structure.
9. Fix the root cause. After patching, search the whole project for the same pattern and fix every instance, or list the ones skipped and why.
10. Never hard-code values, silence errors, or special-case a test just to make it pass.
11. Patches verify themselves: abort with a clear message if the target text is not found exactly once, and back up the file before writing.
12. Test the patch and show the output. If it cannot be run, say so clearly.
13. End EVERY reply with two lists, "Verified" and "Not verified / risks", and say what the next move is and list the next phases.
14. If a task needs several phases, give the plan and recommendation first and wait for approval before patching.
15. Before any UI or logic change, search the docs and existing code for the established pattern and follow it. State which doc or file you followed.
16. Reuse existing components, CSS tokens and helpers (packages/tokens, packages/ui). No new variant of something that exists. Never hard-code colours, spacing, sizes or fonts outside the tokens.
17. When a decision changes (style, data source, rule), tell the user which doc to update so docs never fall behind code.
18. Never say you cannot access the user's computer without first trying a tool call. If a tool fails, show the exact error. If tools are deferred, load them and retry once before reporting a problem.
19. docs/MASTER_PLAN.md is the only source of names. Its "Names" table lists every role, page, menu item and button label. Use those exact words in screens, menus, code identifiers, docs and replies. Never swap in a synonym (for example "Provider" for "Vendor").
20. If a name is not in the Names table, STOP and ask the user. Propose the name with the plan line it comes from, then wait. Never pick a name on the user's behalf.
21. Before building or changing any screen, quote the plan line and the name being followed, in the first lines of the reply.
22. COVERAGE CHECK before calling any phase done: list every role in MASTER_PLAN section 3 (Master, Franchise, Vendor, Customer, Driver, Affiliate / Reseller). For each role, name the screen (web or app) where the plan says that role does its work. A role or plan sentence with no screen is a GAP: report it in the same reply, do not wait to be asked. `npm run docs:check` runs the part of this that a script can check.
23. If there is any difference between the code and the plan (a name, a feature, a role), tell the user at once in the same reply. Never fix it silently and never skip it.
24. End every reply with a third list, "Names used", giving each name with its plan line, next to "Verified" and "Not verified / risks".

## Keeping the docs true (this is what makes new sessions consistent)
- docs/MASTER_PLAN.md is the MASTER copy of the design. The claude.ai Project doc
  `design/nearby-services-marketplace-design.md` is a COPY. Change the repo file first.
- docs/STATUS.md is the live state. At the end of every phase or work session update: "Last updated",
  current phase, what is done / not verified, next step, open decisions.
- When docs/MASTER_PLAN.md changes: tell the user to re-upload it to the claude.ai Project doc, then run
  `python3 scripts/check-docs.py --mark-synced`.
- Before every push: update the changelog in readme.txt, then run `npm run docs:check`.

@docs/STATUS.md
@docs/MASTER_PLAN.md
