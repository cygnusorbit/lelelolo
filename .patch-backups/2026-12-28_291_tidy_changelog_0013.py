"""Patch 291 - readme.txt: tidy the 0.0.13 changelog section (grouped under short headings, one line per entry, dates in order, the three
duplicate commit-message lines removed). No fact, number or name is dropped.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-28_291_tidy_changelog_0013.py"""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch, ROOT
OLD_SHA1 = "3ac3d3d6e1bf6facdb35da639e64a443523f6b33"
p = Patch('291_tidy_changelog_0013')
text = (ROOT / 'readme.txt').read_text(encoding='utf-8')
lines = text.split('\n')
start = next((i for i, l in enumerate(lines) if re.match(r'^\s*==\s*0\.0\.13\b.*==\s*$', l)), None)
if start is None:
    p.abort('heading 0.0.13 not found')
end = next((i for i in range(start + 1, len(lines)) if re.match(r'^\s*==\s*\S.*==\s*$', lines[i])), len(lines))
if '    [Translation service]' in lines[start:end]:
    print('skip (already tidy)'); sys.exit(0)
for must in ('Messages as templates: invite texts, notification Thai columns prepared',
             'Translation service page, saved key shown in field, invite message templates, test fixes',
             'Translation system: Translation service page, message templates, app wording, saved key shown in field'):
    if sum(1 for l in lines[start:end] if l.strip().endswith(must)) != 1:
        p.abort('the stray line is not there exactly once: ' + must)

NEW = """  == 0.0.13 (released 2026-12-28) ==
    [Translation service]
  2026-12-28  Key box: a saved key shows inside the box as bullets plus its last 4 letters; click the box to type a new key (patches 286-288, apps/web TranslationServiceManager).
  2026-12-28  Translation service (step 5f, migration 0108, written directly): new page Admin > Translation service. The Master picks Claude or OpenAI, sets its model and pastes its key. The key is saved encrypted (Supabase Vault), never shown again (only Key set and the last 4 letters) and read only by the server. The three translate functions use the chosen service (the old Supabase secret ANTHROPIC_API_KEY still works for Claude). Redeploy translate-messages, translate-app-wording and translate-text.
    [Message templates (step 5e)]
  2026-12-28  Invitation messages and the /invite page (5e-5, migration 0107, applied to TEST): the invitation, reminder, nudge, live and tip messages, the "Stop these messages" line and every /invite page text are now message templates, so each switched-on language can have them (English and Thai read as before; other languages show English until written). A campaign's own message and the franchise's message still win.
  2026-12-28  Thai copies removed from notifications and the push queue (5e-4, migration 0106 WRITTEN, NOT yet applied to TEST): Thai now comes only from message templates and notice translations. The apps, send-push and tests no longer read the old columns. Send notice ignores its two Thai arguments.
  2026-12-28  Translate all for messages (5e-3d): fills every message that still shows English in the chosen language, never replaces a text a person wrote (new function translate-messages; it must be deployed).
  2026-12-28  Message templates page (5e-3c, Look and feel): the Master edits the English text of every message and writes it in each language, keeping the {values} each message needs.
  2026-12-28  Inbox in the person's language (5e-3b): the Customer and Vendor apps show a template message in the person's own language (other than English), and the stored text when no translation exists.
  2026-12-28  Messages readable in any language (5e-3a): a message from a template can be read in the person's own language (new function my_notification_texts) and push messages go out in the phone's language. Apps follow in the next step.
  2026-12-28  App messages moved to templates, same wording (5e-2b): driver and Team (New job, Job taken off you, Driver joined your Team; all app messages now use templates); unpaid franchise plan and SOS alert (SOS stays an in-app notice); payouts and documents (payout being prepared, payout paid, document approved/rejected); Pro and franchise billing (Pro on, Pro granted, payment failed, franchise plan); favourites and alerts (shop-open, coupon, offer, new-provider, rebook, invite); Request now and dispatch (new-offer, job-nearby, running-late).
  2026-12-19  Orders and chat messages (5e-2b): order, chat, reschedule and problem-report messages now come from templates, same wording.
  2026-12-19  30 system messages stored as templates with their English and Thai texts, ready to move to any language (5e-2a). Nothing changes for people yet.
  2026-12-19  Groundwork for messages in any language (5e-1): message templates and a Master-only way to write them. Nothing changes for people yet.
    [Translations and languages (steps 1 to 5)]
  2026-12-19  Step 5d-3, part 2: the old Thai columns are removed from the database. Thai is stored only as translations, like every other language.
  2026-12-19  Step 5d-3, part 1: Thai is stored only as translations like every other language; the old Thai columns are no longer read or written (they are dropped in the next step). Thai can now be removed from the language editor.
  2026-12-19  Step 5d-2: English is the only required text; Thai is optional for promos, notices, member tiers, badges and countries, and shows English when empty.
  2026-12-19  Step 5d-1: the apps read Thai promo, category, tier and badge texts from the same translations as every other language (the old Thai columns still back them up).
  2026-12-19  Step 5c-5: the franchise invite message in any language (website: Franchise, Brand); invitation campaigns can be sent in any switched-on language (the invite uses your message in that language; the reminder and later messages go out in English except Thai).
  2026-12-19  Step 5c-4: Country names in any language (website: Admin, Country settings, Country names); a country's Thai name can now be changed there.
  2026-12-19  Step 5c-3: Badge names in any language (website: Admin, Rewards, Badge names); the Rewards badges show them. Also fixed: saving a Thai text for a Promo, Notice, Category or Member tier from the website could be refused by the database.
  2026-12-19  Step 5c-2: Member tier names and benefits in any language (website: Admin, Member tiers); the customer Member screens show them in the chosen language.
  2026-12-19  Step 5c-1b: Category names in any language (website: Admin, Categories, Category names; Translate all categories); the apps show the name in the chosen language. Thai names start empty until Translate all categories is run.
  2026-12-19  Step 5c-1a: the Category disclaimer can be written in any language (website: Admin, Categories, Verification rules); the customer shop screen shows it in the chosen language.
  2026-12-19  Step 5b of 5, App wording: the Master can write or machine-translate the app's own wording for any language (website: Admin, App wording); phones download it once and again only after a change; English and Thai stay built in. Needs the new Edge Function translate-app-wording deployed (with ANTHROPIC_API_KEY) for Translate all.
  2026-12-19  Step 5a of 5: the Language page lists the Country's languages; any language can be chosen (app text stays English until its wording is added); push follows the chosen language.
  2026-12-19  Step 4 of 5: Promos and Notices show in the phone's language when a translation exists (English otherwise); push notices follow the phone's language.
  2026-12-18  Step 3c of 5, Languages: Master page Languages, a Languages offered card on Country settings, Default language lists read the languages table; a new Country now starts with its default language and English.
  2026-12-18  Step 3b of 5: Promos and Notices on the website now have language chips, one title and text box per chosen language, and Translate all, instead of fixed Thai boxes.
  2026-12-18  Step 3a of 5 (no screen yet): remove a translation, the list of languages an item may use, and the translate function accepts any language the Master switched on.
  2026-12-18  Step 2 of 5 (database only): the text of a Promo or Notice in any language is kept in one table, with Thai copied across and kept equal; a machine translation never replaces typed text. No screen yet.
  2026-12-18  Step 1 of 5, Languages (database only): a list of languages and the languages each Country offers; a Country's default language must now be in the list. No screen yet.
    [Fonts and text size]
  2026-12-18  Outfit font: the Master can choose Outfit (English letters, open licence) in Appearance > Text, next to Prompt, Sarabun, Noto Sans Thai and Inter.
  2026-12-18  Text size like Grab: page title 26, section title 20, card title and menu row 17, body 15, caption 12, measured from 36 Grab screenshots (Customer app, Vendor app and website).
    [Fixes and tests]
  2026-12-28  Database tests: a 60 s test limit for packages/db-tests (the 5 s default timed out two heavy dispatch tests on a busy computer; patch 290).
  2026-12-28  Fixed a stale test: the invitation view in packages/supabase now checks its page texts (patch 289, left behind by patch 285).
  2026-12-19  Security hygiene: five database functions now pin their search_path (no change in behaviour).
  2026-12-17  Fix: the Customer app no longer crashes on Home when the phone has no NumberFormat.formatToParts (currency sign now read another way)."""
old_block = '\n'.join(lines[start:end])
dropped = ('Messages as templates: invite texts, notification Thai columns prepared',
           'Translation service page, saved key shown in field, invite message templates, test fixes',
           'Translation system: Translation service page, message templates, app wording, saved key shown in field')
tok = lambda s: set(re.findall(r'[0-9][0-9A-Za-z_.-]*', s))
kept_old = '\n'.join(l for l in lines[start:end] if not any(l.strip().endswith(d) for d in dropped))
missing = sorted(t for t in tok(kept_old) - tok(NEW) if not re.fullmatch(r'20\d\d-\d\d-\d\d', t))
if missing:
    p.abort('these numbers/names would be lost: ' + ', '.join(missing))
trailing = lines[end:]
new_lines = lines[:start] + NEW.split('\n') + trailing
p.rewrite('readme.txt', '\n'.join(new_lines), OLD_SHA1, done_if='    [Translation service]')
p.apply()
