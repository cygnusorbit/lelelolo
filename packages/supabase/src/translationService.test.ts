import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createTranslationServiceApi } from './translationService';

const client = (res: { data?: unknown; error?: { message: string } }) => {
  const rpc = vi.fn(() => Promise.resolve({ data: res.data ?? null, error: res.error ?? null }));
  return { c: { rpc } as unknown as SupabaseClient, rpc };
};

describe('translation service api', () => {
  it('lists the services without any key', async () => {
    const t = client({ data: [{ service: 'claude', model: 'm', key_set: true, key_last4: 'WXYZ', active: true }] });
    expect(await createTranslationServiceApi(t.c).list()).toEqual({ ok: true, data: [{ service: 'claude', model: 'm', keySet: true, keyLast4: 'WXYZ', active: true }] });
    expect(t.rpc).toHaveBeenCalledWith('translation_status');
    expect((await createTranslationServiceApi(client({ data: [{ nope: 1 }] }).c).list()).ok).toBe(false);
    expect((await createTranslationServiceApi(client({ error: { message: 'only the master' } }).c).list()).ok).toBe(false);
  });
  it('saves, removes and chooses through the database functions', async () => {
    const t = client({});
    const api = createTranslationServiceApi(t.c);
    expect((await api.saveKey('openai', 'k')).ok).toBe(true);
    expect(t.rpc).toHaveBeenCalledWith('save_translation_key', { p_service: 'openai', p_key: 'k' });
    await api.removeKey('openai');
    expect(t.rpc).toHaveBeenCalledWith('remove_translation_key', { p_service: 'openai' });
    await api.choose('openai', 'gpt-4o');
    expect(t.rpc).toHaveBeenCalledWith('set_translation_service', { p_service: 'openai', p_model: 'gpt-4o' });
    expect((await createTranslationServiceApi(client({ error: { message: 'bad' } }).c).saveKey('openai', 'k')).ok).toBe(false);
  });
});
