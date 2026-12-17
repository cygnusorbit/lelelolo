"""Phase 31 / part 1: a Names table in docs/MASTER_PLAN.md (the one source of names) and working rules 19-24 in CLAUDE.md.
Every name in the table is taken from the plan's own text (line numbers given). New pages are named after the section 3 role names."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

NAMES = """## Names (use exactly these words)
Master rule: screens, menus, code identifiers, docs and replies use the words below, never a synonym. A name that is not in this table is asked about first (CLAUDE.md rule 20). Line numbers are for docs/MASTER_PLAN.md.

| Name | What it is | Where the plan says it |
|---|---|---|
| **Master** | Platform owner | Section 3, role table |
| **Franchise** | Tenant that owns a territory | Section 3, role table |
| **Franchisee** | The person who uses the franchise dashboard on the website | Who uses what |
| **Vendor** | A solo freelancer, shop or professional. Never "Provider" | Section 3, role table (the word is used throughout the plan) |
| **Customer** | Person who browses, orders and books | Section 3, role table |
| **Driver** | Delivers or travels for a vendor | Section 3, role table |
| **Affiliate / Reseller** | Earns commission from referral codes | Section 3, role table |
| **Customer app**, **vendor app**, **website** | The three products | Who uses what |
| **Look Around**, **Request now**, **On my way** | Customer and vendor screens and buttons | Releases and Who uses what |
| **Founding vendor**, **Verified**, **Free**, **Pro** | Vendor badges and plans | Release 1 and Release 1.1 |
| **Standard**, **White-label** | Franchise plans | Section 3, Franchise row |
| **Fee plan**, **Appearance**, **Home widgets**, **Promos**, **Beta data dashboard** | Website areas the plan names | Interface rule and Release 1 |
| **Help Centre**, **Safety Centre**, **Favourites**, **Saved places**, **Payment methods**, **Settings** | Account tab entries | Interface rule |

**Website menu names that already exist and stay as they are** (the plan does not name them): Overview, Beta, Franchises and staff, Territories and plans, Categories, Fee plans, Pro and plans, Billing report, Affiliates, Rewards, Request now and reminders, Safety and help, Invitation campaigns, Theme.

**Pages named after the role (added 2026-12-13, on the instruction "follow the master plan"):** Vendors, Customers, Drivers.

**Open decision:** the Interface rule line writes the bottom tabs as "provider Home, Jobs, Orders, Messages, Account". The role is Vendor everywhere else, so the wording there is to be decided by the Master.

"""

RULES = """18. Never say you cannot access the user's computer without first trying a tool call. If a tool fails, show the exact error. If tools are deferred, load them and retry once before reporting a problem.
19. docs/MASTER_PLAN.md is the only source of names. Its "Names" table lists every role, page, menu item and button label. Use those exact words in screens, menus, code identifiers, docs and replies. Never swap in a synonym (for example "Provider" for "Vendor").
20. If a name is not in the Names table, STOP and ask the user. Propose the name with the plan line it comes from, then wait. Never pick a name on the user's behalf.
21. Before building or changing any screen, quote the plan line and the name being followed, in the first lines of the reply.
22. COVERAGE CHECK before calling any phase done: list every role in MASTER_PLAN section 3 (Master, Franchise, Vendor, Customer, Driver, Affiliate / Reseller). For each role, name the screen (web or app) where the plan says that role does its work. A role or plan sentence with no screen is a GAP: report it in the same reply, do not wait to be asked. `npm run docs:check` runs the part of this that a script can check.
23. If there is any difference between the code and the plan (a name, a feature, a role), tell the user at once in the same reply. Never fix it silently and never skip it.
24. End every reply with a third list, "Names used", giving each name with its plan line, next to "Verified" and "Not verified / risks".
"""

p = Patch("160_names-table")
p.replace_once("docs/MASTER_PLAN.md", "\n## 4. Approaches considered\n", "\n" + NAMES + "## 4. Approaches considered\n", done_if="## Names (use exactly these words)")
p.replace_once("CLAUDE.md", "18. Never say you cannot access the user's computer without first trying a tool call. If a tool fails, show the exact error. If tools are deferred, load them and retry once before reporting a problem.\n", RULES, done_if="19. docs/MASTER_PLAN.md is the only source of names.")
p.apply()
