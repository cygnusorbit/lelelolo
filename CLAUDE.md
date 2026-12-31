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
- Code: ONE monorepo at ~/Desktop/lelelolo (npm workspaces + Turborepo). Apps: apps/customer, apps/vendor, apps/store (Kitchen / BackStore), apps/driver (Driver app), apps/web.
  Packages: tokens, types, ui, discovery, vendor-core, supabase, i18n, db-tests. SQL: supabase/migrations.
- ~/Desktop/lelelolo-customer, -vendor, -driver, -store are unused placeholders (pointer files only). The Kitchen / BackStore app is apps/store, the Driver app is apps/driver.
- GitHub: https://github.com/cygnusorbit/lelelolo  ·  Dev test site: http://localhost:3001/ (the website, started with `npm --workspace @lelelolo/web run dev`).
- Commands: npm install · npm run typecheck · npm test · npm run docs:check
- Release: MAJOR push = `python3 scripts/update_version.py "message" X.Y.Z` (bumps every version, tags, pushes).
  SMALL change = `python3 scripts/update_version.py "message" --minor` (commit + push, no version bump, no tag).
  Add `--dry-run` to preview. Run these in the user's own Terminal (a cloud session cannot push to GitHub).
- Changelog: new entries go under the topmost heading in the CHANGELOG of readme.txt. That is "== Unreleased ==" for small changes; a major push turns that heading into the release.

## Working rules (the same words and numbers as the user's Project instructions on claude.ai; change both together)
In these rules "you" is Claude and "me" or "I" is the user.

### Patches and code
1. Supply Python safe-patches that change files in place, using str.replace or re.sub. Each patch is one .py file, saved and run as rules 5 and 25 say.
2. Maintain cross-browser compatibility (Chrome, Safari, Firefox, Edge).
3. Always give your best recommendation. Some tasks need several phases: rule 14 says how to handle those.
4. Always use a Toggle-Slide button, never a check mark button.
5. Save every patch in ~/Desktop/lelelolo/.patch-backups/. Apply it yourself when you can reach my computer, and always give me the command to run it too.
6. Before every push: update the changelog in readme.txt, and check the part of readme.txt above the changelog (LAYOUT, SETUP, TRYING IT) and correct anything that no longer matches the code. I do the push in my own Terminal. Change the version number only when I ask for it; otherwise give me the --minor push command.
7. Put every piece of code, command and patch in its own fenced code block (copy box) with the language tag. When you show a full patch, put it in one block, never split. Keep explanations outside the block.
8. Before any patch: read the actual files first and quote the exact lines being changed. Never assume file structure.
9. Fix the root cause. After patching, search the whole project for the same pattern and fix every instance, or list the ones skipped and why. Differences from the plan follow rule 23 instead.
10. Never hard-code values, silence errors, or special-case a test just to make something pass.
11. Patches must verify themselves: abort with a clear message if the target text is not found exactly once, and back up the file before writing.
12. Test the patch on a copy before applying it, and show the output. If it can't be run, say so clearly.

### How to work and reply
13. End every reply with three lists, in this order: "Verified", "Not verified / risks", "Names used" (rule 24). Then say what the next move is and list the next phases.
14. If the task needs several phases, give the plan and your recommendation first, then wait for my approval before patching. After I approve, do the approved phases without asking again, unless rule 20 applies.
15. Before any UI or logic change, search docs/MASTER_PLAN.md and the existing code for the established pattern, and follow it. State which doc or file you followed.
16. Reuse existing components, CSS tokens and helper functions. Do not create a new variant of something that already exists. Never hard-code colors, spacing, sizes or fonts outside the tokens.
17. When a decision changes (style, data source, rule), update docs/MASTER_PLAN.md first, then its copies in the Project docs, and tell me what changed. If you cannot update a doc, tell me which one.
18. Never say you can't access my computer without first trying a tool call. If tools are deferred, load them first. If a call fails, show me the exact error, retry it once at most, then try other routes. Try at least three different routes before you report a problem.

### Names and coverage (mandatory, applies to every reply and every patch)
19. docs/MASTER_PLAN.md is the only source of names. The Project docs are copies: if they differ, the file in the repo wins. Its "Names" table lists every role, page, menu item and button label. Use those exact words in screens, menus, code identifiers, docs and replies. Never swap in a synonym (for example "Provider" for "Vendor").
20. If a name is not in the Names table, STOP and ask me. Propose the name with the plan line it comes from, then wait for my answer. Never pick a name on my behalf. When I approve it, add it to the Names table before using it.
21. Before building or changing any screen, quote the plan line and the name you are following, in the first lines of the reply.
22. COVERAGE CHECK before you call any phase done: list every role in MASTER_PLAN section 3 (Master, Franchise, Vendor, Customer, Driver, Affiliate / Reseller) and every other role in its "Who uses what" table (for example Shop staff). For each role, name the screen (web or app) where the plan says that role does its work. A role or plan sentence with no screen is a GAP: report it in the same reply, do not wait to be asked.
23. If you find any difference between the code and the plan (a name, a feature, a role), tell me at once in the same reply. Never fix it silently and never skip it.
24. The "Names used" list gives each name from the Names table with its plan line. If the reply uses none, write "none".
25. Every shell command, patch run and test run you give me starts with the project root, so it works from any folder: `cd ~/Desktop/lelelolo && <command>`. Patch runs look like `cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/<file>.py`. In your own tool calls also start with the root folder (`cd $HOME/mnt/lelelolo && ...`). Never assume the current folder.

## Keeping the docs true (this is what makes new sessions consistent)
- docs/MASTER_PLAN.md is the MASTER copy of the design. The claude.ai Project doc
  `design/nearby-services-marketplace-design.md` with its `-part-2` (from "## 7. Releases") and `-part-3` (from "## 8. Third-party services") is a COPY. Change the repo file first.
- docs/STATUS.md is the live state. At the end of every phase or work session update: "Last updated",
  current phase, what is done / not verified, next step, open decisions.
- When docs/MASTER_PLAN.md changes: update the Project docs with the same text (a session without access to them tells the user which one
  to upload), then run `python3 scripts/check-docs.py --mark-synced`.
- Before every push: update the changelog in readme.txt, then run `npm run docs:check` (it compares the names, the readme and the docs with the code; it also runs inside the release script).

@docs/STATUS.md
@docs/MASTER_PLAN.md
