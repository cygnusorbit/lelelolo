import { describe, expect, it } from 'vitest';
import { inviteEnglishTexts, batchPeople, FunnelSchema, inviteLink, normalizeContact, parseCampaignDraft, parsePeople, parsePendingInvite, partnerAppInviteUrl, queueToCsv, stagePercent, sumUploads, toInviteView } from './campaign';
import { friendlyOrderError } from './orderView';

describe('campaign contacts', () => {
  it('writes phone numbers in one form like the database', () => {
    expect(normalizeContact('sms', '081-234 5678')).toBe('+66812345678');
    expect(normalizeContact('sms', '+66 81 234 5678')).toBe('+66812345678');
    expect(normalizeContact('sms', '0066812345678')).toBe('+66812345678');
    expect(normalizeContact('sms', '66812345678')).toBe('+66812345678');
    expect(normalizeContact('sms', '+14155550123')).toBe('+14155550123');
    expect(normalizeContact('sms', 'abc')).toBeNull();
    expect(normalizeContact('sms', '123')).toBeNull();
  });
  it('checks emails and LINE ids', () => {
    expect(normalizeContact('email', ' Shop@Example.com ')).toBe('shop@example.com');
    expect(normalizeContact('email', 'nope')).toBeNull();
    expect(normalizeContact('line', '@ShopLine')).toBe('shopline');
    expect(normalizeContact('line', 'a b')).toBeNull();
  });
});

describe('reading a pasted list', () => {
  it('reads name and contact, a lone contact, quotes and a header, and reports bad lines', () => {
    const r = parsePeople('sms', 'name,contact\nSomchai,081 234 5678\n"Lee, Ann";0899999999\n0877777777\n\nbad,xyz');
    expect(r.people).toEqual([{ name: 'Somchai', contact: '081 234 5678' }, { name: 'Lee, Ann', contact: '0899999999' }, { name: '', contact: '0877777777' }]);
    expect(r.problems).toEqual([{ line: 6, text: 'bad,xyz' }]);
  });
  it('splits long lists into batches of 500', () => {
    const people = Array.from({ length: 1001 }, (_, i) => ({ name: '', contact: String(i) }));
    expect(batchPeople(people).map((b) => b.length)).toEqual([500, 500, 1]);
  });
});

describe('campaign form and numbers', () => {
  const base = { name: ' Hardware ', channel: 'sms' as const, language: 'th' as const, template: '', sendAt: '' };
  it('checks the form', () => {
    expect(parseCampaignDraft(base)).toEqual({ ok: true, args: { p_name: 'Hardware', p_channel: 'sms', p_language: 'th', p_template: null, p_send_at: null } });
    expect(parseCampaignDraft({ ...base, name: ' ' })).toEqual({ ok: false, problem: 'name' });
    expect(parseCampaignDraft({ ...base, template: 'x'.repeat(401) })).toEqual({ ok: false, problem: 'template' });
    const t = parseCampaignDraft({ ...base, sendAt: '2026-12-20T10:00:00Z' });
    expect(t.ok && t.args.p_send_at).toBe('2026-12-20T10:00:00.000Z');
  });
  it('adds up uploads and works out percentages', () => {
    expect(sumUploads([{ added: 1, invalid: 2, opted_out: 0, duplicate: 1, over_limit: 0 }, { added: 3, invalid: 0, opted_out: 1, duplicate: 0, over_limit: 2 }])).toEqual({ added: 4, invalid: 2, opted_out: 1, duplicate: 1, over_limit: 2 });
    expect(stagePercent(1, 3)).toBe(33);
    expect(stagePercent(1, 0)).toBe(0);
    expect(FunnelSchema.safeParse({ people: 1 }).success).toBe(false);
  });
  it('builds links and the queue file', () => {
    expect(inviteLink('https://lelelolo.com/', 'abc')).toBe('https://lelelolo.com/invite/abc');
    expect(partnerAppInviteUrl('abc')).toBe('lelelolo-partner://invite/abc');
    expect(queueToCsv([{ id: '1', campaign_id: 'c', step: 'invite', channel: 'sms', contact: '+66812345678', body: 'Hi, "you"\nlink', due_at: '' }])).toBe('contact,step,message\n+66812345678,invite,"Hi, ""you""\nlink"');
    expect(toInviteView({ valid: true, language: 'th', brand: null })).toEqual({ valid: true, language: 'th', brand: null, optedOut: false, texts: inviteEnglishTexts('lelelolo') });
    expect(toInviteView({ valid: false })).toMatchObject({ valid: false, language: 'en', brand: null, optedOut: false });
  });
  it('shows the texts the database sent, in any language, and English for any that are missing or blank', () => {
    const v = toInviteView({ valid: true, language: 'vi', brand: 'Home Pros', texts: { page_title: 'Home Pros mời bạn', stop_button: '  ' } });
    expect(v.language).toBe('vi');
    expect(v.texts.page_title).toBe('Home Pros mời bạn');
    expect(v.texts.stop_button).toBe('Stop these messages');
    expect(v.texts.open_app).toBe('Open the partner app');
    expect(inviteEnglishTexts('Home Pros').page_title).toBe('Home Pros invites you to put your services online');
  });
});

describe('campaign error messages', () => {
  it('maps database messages to keys', () => {
        const msgs = ['campaign not found', 'invite not found', 'invite already used', 'only providers can use an invite', 'say where these people agreed to be contacted', 'too many people at once (500 at most)', 'a campaign can have 5000 people at most', 'campaign is closed', 'channel is not allowed', 'campaign name is missing or too long', 'the list of people is not valid', 'contact looks wrong', 'campaign numbers out of range', 'web address for invite links is not valid'];
    const shown = msgs.map((m) => friendlyOrderError(m));
    expect(new Set(shown).size).toBeGreaterThanOrEqual(10);
    for (const s of shown) expect(s).not.toBe(friendlyOrderError('something else entirely'));
    expect(friendlyOrderError('invite already used')).toMatch(/already used/i);
    expect(friendlyOrderError('say where these people agreed to be contacted')).toMatch(/agreed/i);
  });
});

describe('pending invite', () => {
  it('reads a saved invitation and ignores anything else', () => {
    expect(parsePendingInvite('{"token":"0123456789abcdef","tries":2}')).toEqual({ token: '0123456789abcdef', tries: 2 });
    for (const bad of [null, '', 'x', '{"token":"nope","tries":0}', '{"token":"0123456789abcdef","tries":-1}', '[]', '{"tries":1}']) expect(parsePendingInvite(bad)).toBeNull();
  });
});
