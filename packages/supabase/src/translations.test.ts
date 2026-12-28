import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createTranslationsApi } from './translations';

const ID = '123e4567-e89b-12d3-a456-426614174000';
/** Stand-in for supabase-js: rpc answers by function name, functions.invoke answers by language. */
const fake = (rpcs: Record<string, unknown>, translateBy: (target: string) => { translations?: (string | null)[]; error?: boolean }) => {
  const calls: { fn: string; args: unknown }[] = [];
  const client = {
    rpc: vi.fn(async (fn: string, args: unknown) => { calls.push({ fn, args }); const a = rpcs[fn]; return typeof a === 'function' ? { data: (a as (x: unknown) => unknown)(args), error: null } : { data: a ?? null, error: null }; }),
    functions: { invoke: vi.fn(async (_n: string, o: { body: { target: string } }) => { const r = translateBy(o.body.target); return r.error ? { data: null, error: { message: 'x' } } : { data: { translations: r.translations }, error: null }; }) },
  } as unknown as SupabaseClient;
  return { client, calls };
};

describe('translations api', () => {
  it('reads the languages an item may use', async () => {
    const { client } = fake({ languages_for_franchise: [{ code: 'th', name_en: 'Thai', native_name: 'ไทย', right_to_left: false, position: 20 }] }, () => ({}));
    expect(await createTranslationsApi(client).languages(null)).toEqual({ ok: true, data: [{ code: 'th', nameEn: 'Thai', nativeName: 'ไทย', rightToLeft: false }] });
  });
  it('Translate all fills only empty places, skips English, and reports a language that failed', async () => {
    const { client, calls } = fake({ save_translation: true }, (t) => (t === 'ar' ? { error: true } : { translations: t === 'vi' ? ['Xin chào'] : ['x', 'y'] }));
    const api = createTranslationsApi(client);
    const r = await api.translateMissing({
      entity: 'promo', id: ID, source: { title: 'Hello', body: '' }, languages: ['en', 'th', 'vi', 'ar'],
      existing: [{ field: 'title', language_code: 'th', text_value: 'สวัสดี', source: 'typed' }],
    });
    expect(r).toEqual({ ok: true, data: { written: 1, failedLanguages: ['ar'] } });
    const saves = calls.filter((c) => c.fn === 'save_translation').map((c) => c.args);
    expect(saves).toEqual([{ p_entity: 'promo', p_id: ID, p_field: 'title', p_language: 'vi', p_text: 'Xin chào', p_source: 'machine' }]);
  });
  it('does not count a text the server refused to overwrite', async () => {
    const { client } = fake({ save_translation: false }, () => ({ translations: ['x'] }));
    const r = await createTranslationsApi(client).translateMissing({ entity: 'notice', id: ID, source: { title: 'Hi', body: '' }, languages: ['vi'], existing: [] });
    expect(r).toEqual({ ok: true, data: { written: 0, failedLanguages: [] } });
  });
});
