import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { appWordingSource, createAppWordingApi } from './appWording';

const rpcClient = (res: { data?: unknown; error?: { message: string } }) => {
  const rpc = vi.fn(() => Promise.resolve({ data: res.data ?? null, error: res.error ?? null }));
  const invoke = vi.fn(() => Promise.resolve({ data: res.data ?? null, error: res.error ?? null }));
  const order = vi.fn(() => Promise.resolve({ data: res.data ?? null, error: res.error ?? null }));
  const eq = vi.fn(() => ({ order }));
  const select = vi.fn(() => ({ eq }));
  const from = vi.fn(() => ({ select }));
  return { client: { rpc, from, functions: { invoke } } as unknown as SupabaseClient, rpc, invoke, from, eq };
};

describe('app wording source (what the apps read)', () => {
  it('reads the version', async () => {
    const { client, rpc } = rpcClient({ data: '2-100' });
    expect(await appWordingSource(client).version('vi')).toBe('2-100');
    expect(rpc).toHaveBeenCalledWith('app_texts_version', { p_language: 'vi' });
  });
  it('gives null when the version cannot be read', async () => {
    expect(await appWordingSource(rpcClient({ error: { message: 'offline' } }).client).version('vi')).toBeNull();
    expect(await appWordingSource(rpcClient({ data: 5 }).client).version('vi')).toBeNull();
  });
  it('reads the texts as a key to text map, and null on an error or a bad answer', async () => {
    const good = rpcClient({ data: [{ key: 'a.b', text_value: 'Xin chào' }] });
    expect(await appWordingSource(good.client).texts('vi')).toEqual({ 'a.b': 'Xin chào' });
    expect(good.rpc).toHaveBeenCalledWith('app_texts_for', { p_language: 'vi' });
    expect(await appWordingSource(rpcClient({ error: { message: 'x' } }).client).texts('vi')).toBeNull();
    expect(await appWordingSource(rpcClient({ data: [{ nope: 1 }] }).client).texts('vi')).toBeNull();
  });
});

describe('app wording api (the Master)', () => {
  it('lists the saved texts of a language', async () => {
    const { client, from, eq } = rpcClient({ data: [{ key: 'a.b', text_value: 'Xin', source: 'machine' }] });
    const r = await createAppWordingApi(client).list('vi');
    expect(from).toHaveBeenCalledWith('app_texts');
    expect(eq).toHaveBeenCalledWith('language_code', 'vi');
    expect(r.ok && r.data).toEqual([{ key: 'a.b', text: 'Xin', source: 'machine' }]);
  });
  it('saves and removes through the database functions', async () => {
    const { client, rpc } = rpcClient({ data: true });
    const api = createAppWordingApi(client);
    expect(await api.save('a.b', 'vi', 'Xin')).toEqual({ ok: true, data: true });
    expect(rpc).toHaveBeenCalledWith('save_app_text', { p_key: 'a.b', p_language: 'vi', p_text: 'Xin', p_source: 'typed' });
    expect(await api.remove('a.b', 'vi')).toEqual({ ok: true, data: true });
    expect(rpc).toHaveBeenCalledWith('delete_app_text', { p_key: 'a.b', p_language: 'vi' });
  });
  it('reports a refusal as a failure', async () => {
    const r = await createAppWordingApi(rpcClient({ error: { message: 'only the master can change the app wording' } }).client).save('a.b', 'vi', 'x');
    expect(r.ok).toBe(false);
  });
  it('translates in the same order and reports a missing service', async () => {
    const good = rpcClient({ data: { translations: ['Xin', null] } });
    const items = [{ key: 'a', text: 'Hi' }, { key: 'b', text: 'Bye {{n}}' }];
    const r = await createAppWordingApi(good.client).translate(items, 'vi');
    expect(good.invoke).toHaveBeenCalledWith('translate-app-wording', { body: { items, target: 'vi' } });
    expect(r.ok && r.data).toEqual(['Xin', null]);
    expect((await createAppWordingApi(rpcClient({ error: { message: 'x' } }).client).translate(items, 'vi')).ok).toBe(false);
    expect((await createAppWordingApi(rpcClient({ data: { translations: ['only one'] } }).client).translate(items, 'vi')).ok).toBe(false);
  });
});
