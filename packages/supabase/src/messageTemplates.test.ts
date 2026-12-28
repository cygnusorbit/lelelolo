import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createMessageTemplatesApi } from './messageTemplates';

const client = (res: { data?: unknown; error?: { message: string } }) => {
  const invoke = vi.fn(() => Promise.resolve({ data: res.data ?? null, error: res.error ?? null }));
  const done = Promise.resolve({ data: res.data ?? null, error: res.error ?? null });
  const rpc = vi.fn(() => done);
  const order = vi.fn(() => done);
  const eq = vi.fn(() => ({ order }));
  const select = vi.fn(() => ({ order, eq }));
  const from = vi.fn(() => ({ select }));
  return { c: { rpc, from, functions: { invoke } } as unknown as SupabaseClient, rpc, from, eq, invoke };
};

describe('message templates api', () => {
  it('lists the templates and the texts of one language', async () => {
    const t = client({ data: [{ key: 'order.accepted', title_en: 'Order accepted', body_en: '' }] });
    expect(await createMessageTemplatesApi(t.c).listTemplates()).toEqual({ ok: true, data: [{ key: 'order.accepted', titleEn: 'Order accepted', bodyEn: '' }] });
    expect(t.from).toHaveBeenCalledWith('message_templates');
    const x = client({ data: [{ key: 'order.accepted', title: 'Đã nhận', body: '', source: 'machine' }] });
    expect(await createMessageTemplatesApi(x.c).listTexts('vi')).toEqual({ ok: true, data: [{ key: 'order.accepted', title: 'Đã nhận', body: '', source: 'machine' }] });
    expect(x.from).toHaveBeenCalledWith('message_template_texts');
    expect(x.eq).toHaveBeenCalledWith('language_code', 'vi');
  });
  it('says so when a row cannot be read, and passes a database error on', async () => {
    expect((await createMessageTemplatesApi(client({ data: [{ nope: 1 }] }).c).listTemplates()).ok).toBe(false);
    expect((await createMessageTemplatesApi(client({ error: { message: 'only the master' } }).c).listTexts('vi')).ok).toBe(false);
  });
  it('saves and removes through the database functions', async () => {
    const t = client({ data: true });
    const api = createMessageTemplatesApi(t.c);
    expect((await api.saveTemplate('order.accepted', 'Order accepted', 'Body')).ok).toBe(true);
    expect(t.rpc).toHaveBeenCalledWith('save_message_template', { p_key: 'order.accepted', p_title_en: 'Order accepted', p_body_en: 'Body' });
    expect(await api.saveText('order.accepted', 'vi', 'Đã nhận', 'Xong')).toEqual({ ok: true, data: true });
    expect(t.rpc).toHaveBeenCalledWith('save_message_text', { p_key: 'order.accepted', p_language: 'vi', p_title: 'Đã nhận', p_body: 'Xong', p_source: 'typed' });
    expect(await api.removeText('order.accepted', 'vi')).toEqual({ ok: true, data: true });
    expect(t.rpc).toHaveBeenCalledWith('delete_message_text', { p_key: 'order.accepted', p_language: 'vi' });
    expect((await createMessageTemplatesApi(client({ data: 'x' }).c).saveText('a', 'vi', 't', 'b')).ok).toBe(false);
  });
  it('asks the translate function and checks the answer has one entry per message', async () => {
    const items = [{ key: 'a.b', title: 'Hi', body: '' }];
    const good = client({ data: { translations: [{ title: 'Xin chào', body: '' }] } });
    expect(await createMessageTemplatesApi(good.c).translate(items, 'vi')).toEqual({ ok: true, data: [{ title: 'Xin chào', body: '' }] });
    expect(good.invoke).toHaveBeenCalledWith('translate-messages', { body: { items, target: 'vi' } });
    expect((await createMessageTemplatesApi(client({ data: { translations: [null] } }).c).translate(items, 'vi'))).toEqual({ ok: true, data: [null] });
    expect((await createMessageTemplatesApi(client({ data: { translations: [] } }).c).translate(items, 'vi')).ok).toBe(false);
    expect((await createMessageTemplatesApi(client({ error: { message: 'boom' } }).c).translate(items, 'vi')).ok).toBe(false);
  });
});
