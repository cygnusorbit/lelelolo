"""Patch 285 - step 5e-5: the invitation page shows its texts in the campaign's language (from message templates, migration 0107).
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-28_285_invite_texts.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch('285_invite_texts')

C = 'packages/types/src/campaign.ts'
p.replace_once(C, """export type InviteView = { valid: boolean; language: 'en' | 'th'; brand: string | null; optedOut: boolean };
export const toInviteView = (r: z.infer<typeof InviteViewSchema>): InviteView => ({ valid: r.valid, language: r.language === 'th' ? 'th' : 'en', brand: r.brand ?? null, optedOut: r.opted_out === true });""",
"""export const inviteTextKeys = ['page_title', 'page_body', 'open_app', 'open_app_note', 'stopped', 'stop_button'] as const;
export type InviteTexts = Record<(typeof inviteTextKeys)[number], string>;
/** English is the base text: shown when the database sends no text (an older database, or a language with none). */
export const inviteEnglishTexts = (sender: string): InviteTexts => ({
  page_title: `${sender} invites you to put your services online`,
  page_body: 'Customers near you find your shop on a map, chat, book and pay in the app. Open the partner app to get started.',
  open_app: 'Open the partner app',
  open_app_note: 'No app yet? Install the lelelolo partner app from your app store, then open this link again.',
  stopped: 'We will not message you again.',
  stop_button: 'Stop these messages',
});
export type InviteView = { valid: boolean; language: string; brand: string | null; optedOut: boolean; texts: InviteTexts };
export const toInviteView = (r: z.infer<typeof InviteViewSchema>): InviteView => {
  const base = inviteEnglishTexts(r.brand ?? 'lelelolo');
  const sent = r.texts ?? {};
  const texts = { ...base };
  for (const k of inviteTextKeys) { const v = sent[k]; if (typeof v === 'string' && v.trim() !== '') texts[k] = v; }
  return { valid: r.valid, language: r.language ?? 'en', brand: r.brand ?? null, optedOut: r.opted_out === true, texts };
};""")
p.replace_once(C, "opted_out: z.boolean().optional() });", "opted_out: z.boolean().optional(), texts: z.record(z.string()).optional() });")

T = 'packages/types/src/campaign.test.ts'
p.replace_once(T, """    expect(toInviteView({ valid: true, language: 'th', brand: null })).toEqual({ valid: true, language: 'th', brand: null, optedOut: false });
    expect(toInviteView({ valid: false })).toEqual({ valid: false, language: 'en', brand: null, optedOut: false });""",
"""    expect(toInviteView({ valid: true, language: 'th', brand: null })).toEqual({ valid: true, language: 'th', brand: null, optedOut: false, texts: inviteEnglishTexts('lelelolo') });
    expect(toInviteView({ valid: false })).toMatchObject({ valid: false, language: 'en', brand: null, optedOut: false });
  });
  it('shows the texts the database sent, in any language, and English for any that are missing or blank', () => {
    const v = toInviteView({ valid: true, language: 'vi', brand: 'Home Pros', texts: { page_title: 'Home Pros mời bạn', stop_button: '  ' } });
    expect(v.language).toBe('vi');
    expect(v.texts.page_title).toBe('Home Pros mời bạn');
    expect(v.texts.stop_button).toBe('Stop these messages');
    expect(v.texts.open_app).toBe('Open the partner app');
    expect(inviteEnglishTexts('Home Pros').page_title).toBe('Home Pros invites you to put your services online');""")
p.replace_once(T, "import { batchPeople,", "import { inviteEnglishTexts, batchPeople,")

W = 'apps/web/src/app/invite/[token]/page.tsx'
p.replace_once(W, """  const sender = view.brand ?? 'lelelolo';
  return (
    <Stack>
      <H1>{view.language === 'th' ? `${sender} เชิญคุณเปิดร้านบนแอป` : `${sender} invites you to put your services online`}</H1>
      <Muted>
        {view.language === 'th'
          ? 'ลูกค้าใกล้คุณจะเห็นร้านบนแผนที่ คุยแชท จอง และชำระเงินได้ในแอป เปิดแอปพาร์ทเนอร์เพื่อเริ่มต้น'
          : 'Customers near you find your shop on a map, chat, book and pay in the app. Open the partner app to get started.'}
      </Muted>
      <Row>
        <a href={partnerAppInviteUrl(token)}><Button label={view.language === 'th' ? 'เปิดแอปพาร์ทเนอร์' : 'Open the partner app'} /></a>
      </Row>
      <Muted>{view.language === 'th' ? 'ยังไม่มีแอป? ติดตั้งแอปพาร์ทเนอร์ของ lelelolo จากร้านแอปของคุณ แล้วเปิดลิงก์นี้อีกครั้ง' : 'No app yet? Install the lelelolo partner app from your app store, then open this link again.'}</Muted>
      {stopped
        ? <Notice kind="ok">{view.language === 'th' ? 'เราจะไม่ส่งข้อความถึงคุณอีก' : 'We will not message you again.'}</Notice>
        : <Row><Button label={view.language === 'th' ? 'ไม่รับข้อความอีก' : 'Stop these messages'} variant="secondary" onClick={() => { void stop(); }} disabled={busy} /></Row>}""",
"""  const t = view.texts;
  return (
    <Stack>
      <H1>{t.page_title}</H1>
      <Muted>{t.page_body}</Muted>
      <Row>
        <a href={partnerAppInviteUrl(token)}><Button label={t.open_app} /></a>
      </Row>
      <Muted>{t.open_app_note}</Muted>
      {stopped
        ? <Notice kind="ok">{t.stopped}</Notice>
        : <Row><Button label={t.stop_button} variant="secondary" onClick={() => { void stop(); }} disabled={busy} /></Row>}""")

H = 'packages/db-tests/src/harness.ts'
p.replace_once(H, "  await db.exec(migration('0106_drop_notification_thai_columns.sql'));", "  await db.exec(migration('0106_drop_notification_thai_columns.sql'));\n  await db.exec(migration('0107_messages_invite.sql'));")

p.replace_once('packages/db-tests/src/campaigns.test.ts',
 "expect(await as(db, 'anon', `select public.open_invite('${token}') as r`)).toEqual([{ r: { valid: true, language: 'en', brand: null, opted_out: false } }]);",
 "expect(await as(db, 'anon', `select public.open_invite('${token}') as r`)).toMatchObject([{ r: { valid: true, language: 'en', brand: null, opted_out: false } }]);")
p.apply()
