import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { inviteEnglishTexts } from '@lelelolo/types';
import { createCampaignApi } from './campaigns';

const rpcClient = (replies: { data?: unknown; error?: { message: string } | null }[]) => {
  const rpc = vi.fn(() => { const r = replies.shift() ?? {}; return Promise.resolve({ data: r.data ?? null, error: r.error ?? null }); });
  return { api: createCampaignApi({ rpc } as unknown as SupabaseClient), rpc };
};
const draft = { name: 'Hardware', channel: 'sms' as const, language: 'en' as const, template: '', sendAt: '' };
const counts = (n: number) => ({ added: n, invalid: 0, opted_out: 0, duplicate: 0, over_limit: 0 });

describe('campaign api', () => {
  it('creates a campaign through the function and refuses a bad form without a request', async () => {
    const { api, rpc } = rpcClient([{ data: 'c1' }]);
    expect(await api.create('f1', draft)).toEqual({ ok: true, data: 'c1' });
    expect(rpc).toHaveBeenCalledWith('create_campaign', { p_franchise: 'f1', p_name: 'Hardware', p_channel: 'sms', p_language: 'en', p_template: null, p_send_at: null });
    expect((await api.create('f1', { ...draft, name: '' })).ok).toBe(false);
    expect(rpc).toHaveBeenCalledTimes(1);
  });
  it('uploads in batches of 500 and adds the counts', async () => {
    const { api, rpc } = rpcClient([{ data: counts(500) }, { data: counts(1) }]);
    const people = Array.from({ length: 501 }, (_, i) => ({ name: '', contact: String(i) }));
    expect(await api.addPeople('c1', people, ' Trade list ')).toEqual({ ok: true, data: counts(501) });
    expect(rpc).toHaveBeenCalledTimes(2);
    expect(rpc).toHaveBeenNthCalledWith(1, 'add_campaign_recipients', expect.objectContaining({ p_consent_source: 'Trade list' }));
  });
  it('stops at the first refused batch with plain words', async () => {
    const { api, rpc } = rpcClient([{ error: { message: 'say where these people agreed to be contacted' } }]);
    const r = await api.addPeople('c1', Array.from({ length: 900 }, () => ({ name: '', contact: '081' })), '');
    expect(r.ok).toBe(false);
    expect(!r.ok && r.message).toMatch(/agreed/i);
    expect(rpc).toHaveBeenCalledTimes(1);
  });
  it('reads the funnel, the opened link and counts of sent messages; wrong shapes fail plainly', async () => {
    const funnel = { people: 1, invited: 1, opened: 1, scans: 0, signed_up: 0, approved: 0, first_job: 0, active_30_days: 0, opted_out: 0, waiting: 0 };
    expect(await rpcClient([{ data: funnel }]).api.funnel('c')).toEqual({ ok: true, data: funnel });
    expect((await rpcClient([{ data: { people: 'x' } }]).api.funnel('c')).ok).toBe(false);
    expect(await rpcClient([{ data: { valid: true, language: 'th', brand: 'Home Pros', opted_out: false } }]).api.openInvite('t')).toEqual({ ok: true, data: { valid: true, language: 'th', brand: 'Home Pros', optedOut: false, texts: inviteEnglishTexts('Home Pros') } });
    const sentTexts = await rpcClient([{ data: { valid: true, language: 'th', brand: 'Home Pros', opted_out: false, texts: { stop_button: 'หยุดรับข้อความ' } } }]).api.openInvite('t');
    expect(sentTexts.ok && sentTexts.data.texts.stop_button).toBe('หยุดรับข้อความ');
    expect(sentTexts.ok && sentTexts.data.texts.open_app).toBe(inviteEnglishTexts('Home Pros').open_app);
    expect(await rpcClient([{ data: 3 }]).api.markSent(['a'])).toEqual({ ok: true, data: 3 });
    expect((await rpcClient([{ data: 'x' }]).api.markSent(['a'])).ok).toBe(false);
  });
  it('claims and opts out by token, and shows database errors in plain words', async () => {
    const { api, rpc } = rpcClient([{}, { error: { message: 'invite already used' } }, {}]);
    expect(await api.claimInvite('abc')).toEqual({ ok: true, data: null });
    expect(rpc).toHaveBeenCalledWith('claim_invite', { p_token: 'abc' });
    const used = await api.claimInvite('abc');
    expect(!used.ok && used.message).toMatch(/already used/i);
    expect((await api.optOutInvite('abc')).ok).toBe(true);
    expect(rpc).toHaveBeenLastCalledWith('opt_out_invite', { p_token: 'abc' });
  });
});
