"""Patch 282: Translations step 4. The apps read Promo and Notice translations (English when a text is missing); push notices pick the phone's language. Migration 0083 is already written and applied."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("282_read_translations")
p.create("packages/types/src/contentTexts.ts", r"""import { z } from 'zod';

/** One translated text as the read functions my_promo_translations and my_notice_translations return it. */
export const TranslatedTextRowSchema = z.object({ entity_id: z.string().uuid(), field: z.enum(['title', 'body']), text_value: z.string() });
export type TranslatedTextRow = z.infer<typeof TranslatedTextRowSchema>;
export type TranslatedTexts = { title?: string; body?: string };

export const groupTranslatedTexts = (rows: readonly TranslatedTextRow[]): Map<string, TranslatedTexts> => {
  const byItem = new Map<string, TranslatedTexts>();
  for (const r of rows) byItem.set(r.entity_id, { ...byItem.get(r.entity_id), [r.field]: r.text_value });
  return byItem;
};

/** English is the base text and Thai still lives in the item's own columns, so only other languages use translated texts. */
export const translatedFor = (language: string, texts: TranslatedTexts | undefined): TranslatedTexts | undefined => (language === 'en' || language === 'th' ? undefined : texts);
""")
p.create("packages/types/src/contentTexts.test.ts", r"""import { describe, expect, it } from 'vitest';
import { NotificationRowSchema, groupTranslatedTexts, noticeIdOf, toNotificationView, toPromoView, translatedFor, type PromoRow } from './index';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const promo: PromoRow = { id: ID, franchise_id: null, title_en: 'Hi', title_th: 'สวัสดี', body_en: 'Body', body_th: 'ข', action: 'rewards', category_id: null, starts_at: '2026-12-01T00:00:00Z', ends_at: null, sort_order: 0, active: true, placement: 'promo' };

describe('translated texts', () => {
  it('groups rows by item and field', () => {
    const map = groupTranslatedTexts([{ entity_id: ID, field: 'title', text_value: 'Xin chào' }, { entity_id: ID, field: 'body', text_value: 'Nội dung' }]);
    expect(map.get(ID)).toEqual({ title: 'Xin chào', body: 'Nội dung' });
  });
  it('English and Thai never use translated texts', () => {
    expect(translatedFor('en', { title: 'x' })).toBeUndefined();
    expect(translatedFor('th', { title: 'x' })).toBeUndefined();
    expect(translatedFor('vi', { title: 'x' })).toEqual({ title: 'x' });
  });
  it('a promo shows the translation per field and falls back to English for what is missing', () => {
    expect(toPromoView(promo, { title: 'Xin chào' }, 'vi')).toMatchObject({ title: 'Xin chào', body: 'Body' });
    expect(toPromoView(promo, undefined, 'vi')).toMatchObject({ title: 'Hi', body: 'Body' });
    expect(toPromoView(promo, { title: 'Xin chào' }, 'th').title).toBe('สวัสดี');
    expect(toPromoView(promo, { title: 'Xin chào' }, 'en').title).toBe('Hi');
  });
  it('a notification shows the translation of its notice, or English', () => {
    const row = NotificationRowSchema.parse({ id: ID, kind: 'promotions', title: 'Hello', body: 'Body', title_th: 'สวัสดี', body_th: 'ข', data: { noticeId: ID }, read_at: null, created_at: '2026-12-11T03:00:00Z' });
    expect(noticeIdOf(row)).toBe(ID);
    expect(toNotificationView(row, { title: 'Xin chào' }, 'vi')).toMatchObject({ title: 'Xin chào', body: 'Body' });
    expect(toNotificationView(row, undefined, 'vi').title).toBe('Hello');
    expect(toNotificationView(row, { title: 'Xin chào' }, 'th').title).toBe('สวัสดี');
  });
});
""")
p.create("packages/supabase/src/contentTexts.ts", r"""import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { TranslatedTextRowSchema, groupTranslatedTexts, type TranslatedTexts } from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

/** Reads the translated texts of Promos and Notices for the language the person uses. English and Thai need no lookup (they live in the item itself). */
export const createContentTextsApi = (client: SupabaseClient) => {
  const read = async (name: string, args: Record<string, unknown>): Promise<ApiResult<Map<string, TranslatedTexts>>> => {
    const { data, error } = await client.rpc(name, args);
    if (error) return failed(error);
    const parsed = z.array(TranslatedTextRowSchema).safeParse(data);
    return parsed.success ? ok(groupTranslatedTexts(parsed.data)) : unexpected();
  };
  const needsLookup = (language: string): boolean => language !== 'en' && language !== 'th';
  return {
    async promoTexts(ids: readonly string[], language: string): Promise<ApiResult<Map<string, TranslatedTexts>>> {
      if (ids.length === 0 || !needsLookup(language)) return ok(new Map());
      return read('my_promo_translations', { p_ids: [...ids], p_language: language });
    },
    async noticeTexts(language: string): Promise<ApiResult<Map<string, TranslatedTexts>>> {
      if (!needsLookup(language)) return ok(new Map());
      return read('my_notice_translations', { p_language: language });
    },
  };
};
""")
p.create("packages/supabase/src/contentTexts.test.ts", r"""import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createContentTextsApi } from './contentTexts';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const fake = (res: { data?: unknown; error?: { message: string } }) => {
  const rpc = vi.fn(() => Promise.resolve({ data: res.data ?? null, error: res.error ?? null }));
  return { client: { rpc } as unknown as SupabaseClient, rpc };
};

describe('content texts api', () => {
  it('asks nothing for English, Thai or no promos', async () => {
    const { client, rpc } = fake({ data: [] });
    const api = createContentTextsApi(client);
    expect((await api.promoTexts([ID], 'en')).ok).toBe(true);
    expect((await api.promoTexts([ID], 'th')).ok).toBe(true);
    expect((await api.promoTexts([], 'vi')).ok).toBe(true);
    expect((await api.noticeTexts('en')).ok).toBe(true);
    expect(rpc).not.toHaveBeenCalled();
  });
  it('reads the promo texts of another language', async () => {
    const { client, rpc } = fake({ data: [{ entity_id: ID, field: 'title', text_value: 'Xin chào' }] });
    const r = await createContentTextsApi(client).promoTexts([ID], 'vi');
    expect(rpc).toHaveBeenCalledWith('my_promo_translations', { p_ids: [ID], p_language: 'vi' });
    expect(r.ok && r.data.get(ID)).toEqual({ title: 'Xin chào' });
  });
  it('reads the notice texts and reports a bad answer or an error as a failure', async () => {
    const good = fake({ data: [{ entity_id: ID, field: 'body', text_value: 'Nội dung' }] });
    const r = await createContentTextsApi(good.client).noticeTexts('vi');
    expect(good.rpc).toHaveBeenCalledWith('my_notice_translations', { p_language: 'vi' });
    expect(r.ok && r.data.get(ID)).toEqual({ body: 'Nội dung' });
    expect((await createContentTextsApi(fake({ data: [{ nope: 1 }] }).client).noticeTexts('vi')).ok).toBe(false);
    expect((await createContentTextsApi(fake({ error: { message: 'boom' } }).client).noticeTexts('vi')).ok).toBe(false);
  });
});
""")
p.replace_once("packages/types/src/index.ts", "export * from './translations';", "export * from './translations';\nexport * from './contentTexts';")
p.replace_once("packages/supabase/src/index.ts", "export * from './translations';", "export * from './translations';\nexport * from './contentTexts';")
p.replace_once("packages/i18n/src/active.ts", "export const getActiveLocale = (): Locale => activeLocale;\n", "export const getActiveLocale = (): Locale => activeLocale;\n/** The language Promos and Notices are shown in. Today the phone's language; step 5 lets it be any language the Master switched on. */\nexport const getContentLanguage = (): string => activeLocale;\n")
A = "packages/types/src/account.ts"
p.replace_once(A, "import { getActiveLocale, labelMap, type Translate, type TranslationKey } from '@lelelolo/i18n';", "import { getContentLanguage, labelMap, type Translate, type TranslationKey } from '@lelelolo/i18n';\nimport { translatedFor, type TranslatedTexts } from './contentTexts';")
p.replace_once(A, "/** The promo in the phone's language. */\nexport const toPromoView = (r: PromoRow): PromoView => {\n  const thai = getActiveLocale() === 'th';\n  return { id: r.id, title: thai ? r.title_th : r.title_en, body: thai ? r.body_th : r.body_en,", "/** The promo in the phone's language: Thai from its own columns, another language from its translations, English for anything missing. */\nexport const toPromoView = (r: PromoRow, translated?: TranslatedTexts, language: string = getContentLanguage()): PromoView => {\n  const thai = language === 'th';\n  const other = translatedFor(language, translated);\n  return { id: r.id, title: thai ? r.title_th : other?.title || r.title_en, body: thai ? r.body_th : other?.body || r.body_en,")
P = "packages/types/src/platform.ts"
p.replace_once(P, "import { getActiveLocale, labelMap } from '@lelelolo/i18n';", "import { getContentLanguage, labelMap } from '@lelelolo/i18n';\nimport { translatedFor, type TranslatedTexts } from './contentTexts';")
p.replace_once(P, "export const toNotificationView = (row: z.infer<typeof NotificationRowSchema>): NotificationView => {\n  const thai = getActiveLocale() === 'th';\n  return {\n    id: row.id, kind: row.kind,\n    title: thai && row.title_th ? row.title_th : row.title,\n    body: thai && row.body_th !== null ? row.body_th : row.body,", "export const toNotificationView = (row: z.infer<typeof NotificationRowSchema>, translated?: TranslatedTexts, language: string = getContentLanguage()): NotificationView => {\n  const thai = language === 'th';\n  const other = translatedFor(language, translated);\n  return {\n    id: row.id, kind: row.kind,\n    title: thai && row.title_th ? row.title_th : other?.title || row.title,\n    body: thai && row.body_th !== null ? row.body_th : other?.body || row.body,")
p.replace_once(P, "/** Text in the phone's language when a Thai version exists.", "/** The notice a notification came from, when it came from one (its translations are looked up by this id). */\nexport const noticeIdOf = (row: z.infer<typeof NotificationRowSchema>): string | null => idOrNull(row.data.noticeId);\n\n/** Text in the phone's language when a version exists (Thai from its columns, another language from the notice's translations, else English).")
SA = "packages/supabase/src/account.ts"
p.replace_once(SA, "type AccountSettings, type Brand,", "type AccountSettings, type Brand, type TranslatedTexts,")
p.replace_once(SA, "import { translate } from '@lelelolo/i18n';", "import { getContentLanguage, translate } from '@lelelolo/i18n';\nimport { createContentTextsApi } from './contentTexts';")
p.replace_once(SA, "      return parsed.success ? ok(parsed.data.map(toPromoView)) : unexpected();", "      if (!parsed.success) return unexpected();\n      const language = getContentLanguage();\n      // A failed lookup only means the texts show in English; the promos themselves still show.\n      const texts = await createContentTextsApi(client).promoTexts(parsed.data.map((r) => r.id), language);\n      const byId = texts.ok ? texts.data : new Map<string, TranslatedTexts>();\n      return ok(parsed.data.map((r) => toPromoView(r, byId.get(r.id), language)));")
SP = "packages/supabase/src/platform.ts"
p.replace_once(SP, "defaultNotificationPrefs, feedbackProblem, toNotificationView,", "defaultNotificationPrefs, feedbackProblem, noticeIdOf, toNotificationView,")
p.replace_once(SP, "  type PaymentMethodValue,\n", "  type PaymentMethodValue, type TranslatedTexts,\n")
p.replace_once(SP, "import { translate } from '@lelelolo/i18n';", "import { getContentLanguage, translate } from '@lelelolo/i18n';\nimport { createContentTextsApi } from './contentTexts';")
p.replace_once(SP, "      return parsed.success ? ok(parsed.data.map(toNotificationView)) : unexpected();", "      if (!parsed.success) return unexpected();\n      const language = getContentLanguage();\n      // A failed lookup only means the notices show in English.\n      const texts = parsed.data.some((r) => noticeIdOf(r) !== null) ? await createContentTextsApi(client).noticeTexts(language) : null;\n      const byId = texts?.ok ? texts.data : new Map<string, TranslatedTexts>();\n      return ok(parsed.data.map((r) => { const id = noticeIdOf(r); return toNotificationView(r, id ? byId.get(id) : undefined, language); }));")
PU = "supabase/functions/send-push/index.ts"
p.replace_once(PU, "// Each phone gets the Thai text when it registered as Thai (and Thai text exists), otherwise the English text.", "// Each phone gets the Thai text when it registered as Thai (and Thai text exists), otherwise the English text.\n// A notice (data.noticeId) also goes out in a phone's own language when the Master switched it on and the notice has a translation.")
p.replace_once(PU, "  const res = await fetch(EXPO_URL, {", """  const noticeId = typeof input.data?.noticeId === 'string' ? input.data.noticeId : null;
  const others = [...new Set(devices.map((d) => d.locale).filter((l) => l !== 'en' && l !== 'th'))];
  const noticeTexts = new Map<string, { title?: string; body?: string }>();
  if (noticeId && others.length > 0) {
    const { data: active } = await db.from('languages').select('code').eq('active', true).in('code', others);
    const codes = ((active ?? []) as { code: string }[]).map((l) => l.code);
    const { data: found } = codes.length > 0 ? await db.from('translations').select('language_code, field, text_value').eq('entity', 'notice').eq('entity_id', noticeId).in('language_code', codes) : { data: [] };
    for (const r of (found ?? []) as { language_code: string; field: 'title' | 'body'; text_value: string }[]) noticeTexts.set(r.language_code, { ...noticeTexts.get(r.language_code), [r.field]: r.text_value });
  }

  const res = await fetch(EXPO_URL, {""")
p.replace_once(PU, "      const thai = d.locale === 'th' && !!input.title_th;\n      return { to: d.token, title: thai ? input.title_th : input.title, body: (thai ? input.body_th : input.body) ?? '', data:", "      const thai = d.locale === 'th' && !!input.title_th;\n      const own = noticeTexts.get(d.locale);\n      return { to: d.token, title: thai ? input.title_th : own?.title || input.title, body: (thai ? input.body_th : own?.body || input.body) ?? '', data:")
p.replace_once("docs/STATUS.md", "- Translations, step 3c of 5", "- Translations, step 4 of 5 (2026-12-18, patch 282, migration 0083 on TEST): the apps read Promo translations (my_promo_translations) and the translations of a Notice a Customer received (my_notice_translations), in the phone's language, English for anything missing; the send-push function picks the phone's language for a notice; a phone can register any language the Master switched on. The apps still offer only English and Thai, so a third language shows only after step 5 (app wording). send-push is NOT redeployed. Not seen on a phone.\n- Translations, step 3c of 5")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-19  Translations (step 4 of 5): Promos and Notices show in the phone's language when a translation exists (English otherwise); push notices follow the phone's language.\n")
p.apply()
