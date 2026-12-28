"""Patch 284 - step 5e-4: nothing reads or writes notifications/push_outbox title_th/body_th any more (migration 0106 drops them).
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-28_284_drop_notification_thai.py"""
import re, sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
from _patchlib import Patch

p = Patch('284_drop_notification_thai')

def sub_once(rel, pattern, repl, flags=re.S):
    path = __import__('_patchlib').ROOT / rel
    if not path.exists(): p.abort(f'{rel} not found')
    cur = p._current(path)
    if len(re.findall(pattern, cur, flags)) != 1:
        if re.search(re.escape(repl), cur): p.notes.append(f'skip (already applied): {rel}'); return
        p.abort(f'{rel}: pattern found {len(re.findall(pattern, cur, flags))} times (need 1): {pattern[:120]}')
    p._set(path, re.sub(pattern, lambda m: repl, cur, count=1, flags=flags))

TH = "(select r.{f} from app.render_message(data->>'messageKey', 'th', coalesce(data->'messageParams', '{{}}'::jsonb)) r)"
thT, thB = TH.format(f='title'), TH.format(f='body')

# --- types
T = 'packages/types/src/platform.ts'
p.replace_once(T, "  title_th: z.string().nullable(),\n  body_th: z.string().nullable(),\n", "")
p.replace_once(T, "(the message template's text, else Thai from its columns, else another language from the notice's translations, else English)", "(the message template's text, else the notice's translation, else English)")
p.replace_once(T, "  const thai = language === 'th';\n  const other", "  const other")
p.replace_once(T, "title: message?.title || (thai && row.title_th ? row.title_th : other?.title || row.title),", "title: message?.title || other?.title || row.title,")
p.replace_once(T, "body: message ? message.body : thai && row.body_th !== null ? row.body_th : other?.body || row.body,", "body: message ? message.body : other?.body || row.body,")
p.replace_once('packages/supabase/src/platform.ts', "select('id, kind, title, body, title_th, body_th, data, read_at, created_at')", "select('id, kind, title, body, data, read_at, created_at')")

# --- types tests
p.replace_once('packages/types/src/platform.test.ts', "title_th: 'ผู้ให้บริการรับคำสั่งแล้ว', body_th: '', ", "")
p.replace_once('packages/types/src/platform.test.ts', "row({ title_th: null, body_th: null, data:", "row({ data:")
p.replace_once('packages/types/src/platform.test.ts', "  it('reads English by default and Thai on a Thai phone, and finds the order to open', () => {", "  it('reads English by default and the translated text on a Thai phone, and finds the order to open', () => {")
p.replace_once('packages/types/src/platform.test.ts', "expect(toNotificationView(NotificationRowSchema.parse(row())).title).toMatch(THAI);", "expect(toNotificationView(NotificationRowSchema.parse(row()), { title: 'ผู้ให้บริการรับคำสั่งแล้ว' }, 'th').title).toMatch(THAI);")
p.replace_once('packages/types/src/contentTexts.test.ts', "title_th: 'สวัสดี', body_th: 'ข', data: { noticeId: ID }", "data: { noticeId: ID }")
p.replace_once('packages/types/src/contentTexts.test.ts', "expect(toNotificationView(row, { title: 'Xin chào' }, 'th').title).toBe('สวัสดี');", "expect(toNotificationView(row, { title: 'สวัสดี' }, 'th').title).toBe('สวัสดี');")
p.replace_n('packages/supabase/src/platform.test.ts', "title_th: null, body_th: null, ", "", 2)

# --- send-push
S = 'supabase/functions/send-push/index.ts'
p.replace_once(S, '"title": "...", "body": "...", "title_th": "...", "body_th": "...", "data"', '"title": "...", "body": "...", "data"')
p.replace_once(S, "body?: string; title_th?: string | null; body_th?: string | null; data?", "body?: string; data?")
p.replace_once(S, "      const thai = d.locale === 'th' && !!input.title_th;\n", "")
p.replace_once(S, "title: tpl ? tpl.title : thai ? input.title_th : own?.title || input.title, body: (tpl ? tpl.body : thai ? input.body_th : own?.body || input.body) ?? ''", "title: tpl ? tpl.title : own?.title || input.title, body: (tpl ? tpl.body : own?.body || input.body) ?? ''")

# --- harness
H = 'packages/db-tests/src/harness.ts'
p.replace_once(H, "  await db.exec(migration('0105_my_notification_texts.sql'));", "  await db.exec(migration('0105_my_notification_texts.sql'));\n  await db.exec(migration('0106_drop_notification_thai_columns.sql'));")

# --- db tests: Thai is now read from the template, not from a stored copy
D = 'packages/db-tests/src/'
JOIN = "from notifications n join public.my_notification_texts('th') t on t.id = n.id"
M = D + 'messageSeed.test.ts'
sub_once(M, r"select kind, title, body, title_th, body_th, data from notifications`", f"select n.kind, n.title, n.body, t.title as title_th, t.body as title_th_body, n.data {JOIN}`".replace('title_th_body', 'body_th'))
p.replace_once(M, "an unknown message is refused; without a Thai text the Thai copy stays empty", "an unknown message is refused; without a Thai text the Thai phone gets English")
p.replace_once(M, "select title, title_th from notifications`);\n    expect(n).toEqual([{ title: 'Order accepted', title_th: null }]);", f"select n.title, t.title as title_th {JOIN}`);\n    expect(n).toEqual([{{ title: 'Order accepted', title_th: 'Order accepted' }}]);")
p.replace_once(M, "select body, body_th from notifications where title = 'You now have Pro'`", f"select n.body, t.body as body_th {JOIN} where n.title = 'You now have Pro'`")
p.replace_once(M, "select title, body, title_th, data from notifications where title = 'SOS alert'`", f"select n.title, n.body, t.title as title_th, n.data {JOIN} where n.title = 'SOS alert'`")
p.replace_once(D + 'dispatch.test.ts', "select title, title_th, data from push_outbox where", f"select title, {thT} as title_th, data from push_outbox where")
p.replace_once(D + 'driverPush.test.ts', "select title, title_th, body, data from push_outbox where", f"select title, {thT} as title_th, body, data from push_outbox where")
p.replace_once(D + 'earnings.test.ts', "select title, title_th, data from push_outbox where", f"select title, {thT} as title_th, data from push_outbox where")
p.replace_once(D + 'autoPayouts.test.ts', "select body, body_th from notifications where", f"select body, {thB} as body_th from notifications where")
p.replace_once(D + 'unpaidFranchise.test.ts', "select body, body_th, data from notifications where", f"select body, {thB} as body_th, data from notifications where")
p.replace_once(D + 'phase10.test.ts', "'select title, title_th, body, body_th from push_outbox'", f"`select title, {thT} as title_th, body, {thB} as body_th from push_outbox`")
p.replace_once(D + 'thaiReads.test.ts', "  it('the Thai copy of a notice reaches each inbox and push', async () => {", "  it('a notice keeps no Thai copy in the inbox or the push queue (its Thai is a translation)', async () => {")
sub_once(D + 'thaiReads.test.ts', r"expect\(\(await as<\{ title_th: string \| null; body_th: string \| null \}>\(db, ID\.custA, `select title_th, body_th from notifications where title = 'Hi all'`\)\)\)\.toEqual\(\[\{ title_th: 'สวัสดี', body_th: 'ข้อความ' \}\]\);",
 "const cols = await db.query<{ n: number }>(`select count(*)::int as n from information_schema.columns where table_name in ('notifications', 'push_outbox') and column_name in ('title_th', 'body_th')`);\n    expect(cols.rows[0]!.n).toBe(0);\n    expect(await as(db, ID.custA, `select title, body from notifications where title = 'Hi all'`)).toEqual([{ title: 'Hi all', body: 'Body' }]);")
p.apply()
