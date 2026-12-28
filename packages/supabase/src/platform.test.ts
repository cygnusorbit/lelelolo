import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createTranslator, setActiveTranslator } from '@lelelolo/i18n';
import { createPlatformApi } from './platform';

const ID = '123e4567-e89b-12d3-a456-426614174001';
type Res = { data?: unknown; error?: { message: string } | null };
const fake = (res: Res) => {
  const spy = vi.fn();
  const done = { data: res.data ?? null, error: res.error ?? null };
  const chain: Record<string, unknown> = {};
  const handler: ProxyHandler<Record<string, unknown>> = {
    get: (_t, prop: string) => {
      if (prop === 'then') return (r: (v: unknown) => void) => r(done);
      return (...a: unknown[]) => { spy(prop, ...a); return new Proxy(chain, handler); };
    },
  };
  const rpc = (name: string, args: unknown) => { spy('rpc', name, args); return Promise.resolve(done); };
  const client = { from: (t: string) => { spy('from', t); return new Proxy(chain, handler); }, rpc } as unknown as SupabaseClient;
  return { client, spy };
};

describe('platform api', () => {
  it('lists notifications in the person\'s language and ids to open', async () => {
    const { client } = fake({ data: [{ id: ID, kind: 'chat', title: 'New message', body: '', data: { conversationId: ID }, read_at: null, created_at: '2026-12-11T03:00:00Z' }] });
    const r = await createPlatformApi(client).listNotifications();
    expect(r.ok && r.data[0]).toMatchObject({ kind: 'chat', conversationId: ID, read: false });
  });
  it('shows a template message in the person\'s language, and the stored text when the lookup fails or the language is English', async () => {
    const stored = { id: ID, kind: 'orders', title: 'Order accepted', body: 'Stored', data: { messageKey: 'order.accepted' }, read_at: null, created_at: '2026-12-11T03:00:00Z' };
    const build = (rpcRes: Res) => {
      const spy = vi.fn();
      const chain: Record<string, unknown> = {};
      const handler: ProxyHandler<Record<string, unknown>> = { get: (_t, p: string) => (p === 'then' ? (r: (v: unknown) => void) => r({ data: [stored], error: null }) : () => new Proxy(chain, handler)) };
      const client = { from: () => new Proxy(chain, handler), rpc: (n: string, a: unknown) => { spy(n, a); return Promise.resolve({ data: rpcRes.data ?? null, error: rpcRes.error ?? null }); } } as unknown as SupabaseClient;
      return { client, spy };
    };
    setActiveTranslator('en', createTranslator('en'), 'vi');
    const good = build({ data: [{ id: ID, title: 'Đã nhận', body: 'Xong' }] });
    const r1 = await createPlatformApi(good.client).listNotifications();
    expect(r1.ok && r1.data[0]).toMatchObject({ title: 'Đã nhận', body: 'Xong' });
    expect(good.spy).toHaveBeenCalledWith('my_notification_texts', { p_language: 'vi' });
    const bad = build({ error: { message: 'boom' } });
    const r2 = await createPlatformApi(bad.client).listNotifications();
    expect(r2.ok && r2.data[0]).toMatchObject({ title: 'Order accepted', body: 'Stored' });
    setActiveTranslator('en', createTranslator('en'));
    const en = build({ data: [{ id: ID, title: 'X', body: 'Y' }] });
    const r3 = await createPlatformApi(en.client).listNotifications();
    expect(r3.ok && r3.data[0]).toMatchObject({ title: 'Order accepted' });
    expect(en.spy).not.toHaveBeenCalled();
  });
  it('treats a row it cannot read as a plain error', async () => {
    const { client } = fake({ data: [{ id: 'nope' }] });
    expect((await createPlatformApi(client).listNotifications()).ok).toBe(false);
  });
  it('marks all or some as read', async () => {
    const a = fake({ data: 1 });
    await createPlatformApi(a.client).markRead();
    expect(a.spy).toHaveBeenCalledWith('rpc', 'mark_notifications_read', { p_ids: null });
    await createPlatformApi(a.client).markRead([ID]);
    expect(a.spy).toHaveBeenCalledWith('rpc', 'mark_notifications_read', { p_ids: [ID] });
  });
  it('uses all-on settings until the person changes something', async () => {
    expect(await createPlatformApi(fake({ data: null }).client).getPrefs()).toEqual({ ok: true, data: { orders: true, chat: true, alerts: true, promotions: true } });
    const { client, spy } = fake({ data: null });
    await createPlatformApi(client).setPrefs({ orders: true, chat: false, alerts: true, promotions: false });
    expect(spy).toHaveBeenCalledWith('rpc', 'set_notification_prefs', { p_orders: true, p_chat: false, p_alerts: true, p_promotions: false });
  });
  it('analytics consent defaults to off', async () => {
    expect(await createPlatformApi(fake({ data: null }).client).getConsents()).toEqual({ ok: true, data: { analytics: false } });
    expect(await createPlatformApi(fake({ data: { analytics: true } }).client).getConsents()).toEqual({ ok: true, data: { analytics: true } });
  });
  it('blocks, unblocks and lists', async () => {
    const { client, spy } = fake({ data: [{ blocked_id: ID }] });
    const api = createPlatformApi(client);
    await api.blockUser(ID);
    await api.unblock(ID);
    expect(spy).toHaveBeenCalledWith('rpc', 'block_user', { p_user: ID });
    expect(spy).toHaveBeenCalledWith('rpc', 'unblock_user', { p_user: ID });
    expect(await api.listBlocks()).toEqual({ ok: true, data: [{ id: ID }] });
  });
  it('reports with a trimmed note and maps a server refusal to a sentence', async () => {
    const { client, spy } = fake({ data: null });
    await createPlatformApi(client).reportContent('offer', ID, 'spam', '  ');
    expect(spy).toHaveBeenCalledWith('rpc', 'report_content', { p_type: 'offer', p_target: ID, p_reason: 'spam', p_note: null });
    const bad = fake({ error: { message: 'you cannot report yourself' } });
    expect((await createPlatformApi(bad.client).reportContent('user', ID, 'spam')).ok).toBe(false);
  });
  it('checks feedback before sending', async () => {
    const { client, spy } = fake({ data: ID });
    const api = createPlatformApi(client);
    expect(await api.sendFeedback('support', '   ', 'orders')).toEqual({ ok: false, message: 'Write a message first' });
    expect(spy).not.toHaveBeenCalled();
    await api.sendFeedback('support', ' help ', 'orders', 'customer');
    expect(spy).toHaveBeenCalledWith('rpc', 'send_feedback', { p_kind: 'support', p_message: 'help', p_screen: 'orders', p_app: 'customer' });
  });
  it('exports as readable JSON text', async () => {
    const r = await createPlatformApi(fake({ data: { profile: { display_name: 'A' } } }).client).exportData();
    expect(r.ok && JSON.parse(r.data)).toEqual({ profile: { display_name: 'A' } });
    expect((await createPlatformApi(fake({ data: null }).client).exportData()).ok).toBe(false);
  });
  it('reads deletion status and requests or cancels', async () => {
    expect(await createPlatformApi(fake({ data: null }).client).deletionStatus()).toEqual({ ok: true, data: { status: 'none', requestedAtMs: null } });
    const asked = await createPlatformApi(fake({ data: { status: 'requested', requested_at: '2026-12-11T03:00:00Z' } }).client).deletionStatus();
    expect(asked).toEqual({ ok: true, data: { status: 'requested', requestedAtMs: Date.parse('2026-12-11T03:00:00Z') } });
    const cancelled = await createPlatformApi(fake({ data: { status: 'cancelled', requested_at: '2026-12-11T03:00:00Z' } }).client).deletionStatus();
    expect(cancelled).toEqual({ ok: true, data: { status: 'none', requestedAtMs: null } });
    const { client, spy } = fake({ data: null });
    await createPlatformApi(client).requestDeletion();
    await createPlatformApi(client).cancelDeletion();
    expect(spy).toHaveBeenCalledWith('rpc', 'request_account_deletion', undefined);
    expect(spy).toHaveBeenCalledWith('rpc', 'cancel_account_deletion', undefined);
  });
});
