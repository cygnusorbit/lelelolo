import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { LanguageRowSchema, TRANSLATABLE_FIELDS, TranslationRowSchema, toLanguageOption, type LanguageOption, type TranslatableEntity, type TranslatableField, type TranslationRow } from '@lelelolo/types';
import { createTranslateApi } from './translate';
import { failed, ok, unexpected, type ApiResult } from './result';

/** The texts of a Promo or Notice in many languages (website editor). Everything writes through database functions; English stays in the item itself. */
export const createTranslationsApi = (client: SupabaseClient) => {
  const translator = createTranslateApi(client);
  const save = async (entity: TranslatableEntity, id: string, field: TranslatableField, language: string, text: string, source: 'typed' | 'machine'): Promise<ApiResult<boolean>> => {
    const { data, error } = await client.rpc('save_translation', { p_entity: entity, p_id: id, p_field: field, p_language: language, p_text: text, p_source: source });
    if (error) return failed(error);
    return typeof data === 'boolean' ? ok(data) : unexpected();
  };
  return {
    /** The languages an item of this franchise may be written in (null = an item for everyone). */
    async languages(franchiseId: string | null): Promise<ApiResult<LanguageOption[]>> {
      const { data, error } = await client.rpc('languages_for_franchise', { p_franchise: franchiseId });
      if (error) return failed(error);
      const parsed = z.array(LanguageRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toLanguageOption)) : unexpected();
    },
    async list(entity: TranslatableEntity, id: string): Promise<ApiResult<TranslationRow[]>> {
      const { data, error } = await client.from('translations').select('field, language_code, text_value, source').eq('entity', entity).eq('entity_id', id);
      if (error) return failed(error);
      const parsed = z.array(TranslationRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    /** Saves a typed text. Returns false only when nothing was written. */
    save: (entity: TranslatableEntity, id: string, field: TranslatableField, language: string, text: string): Promise<ApiResult<boolean>> => save(entity, id, field, language, text, 'typed'),
    async remove(entity: TranslatableEntity, id: string, field: TranslatableField, language: string): Promise<ApiResult<boolean>> {
      const { data, error } = await client.rpc('delete_translation', { p_entity: entity, p_id: id, p_field: field, p_language: language });
      if (error) return failed(error);
      return typeof data === 'boolean' ? ok(data) : unexpected();
    },
    /**
     * Translate all: fills the places that are still empty, one request per language, and never touches a text that exists (typed or machine).
     * A language the service cannot do is reported in `failedLanguages`; the others still go through.
     */
    async translateMissing(args: { entity: TranslatableEntity; id: string; source: Readonly<Record<TranslatableField, string>>; languages: readonly string[]; existing: readonly TranslationRow[] }): Promise<ApiResult<{ written: number; failedLanguages: string[] }>> {
      let written = 0;
      const failedLanguages: string[] = [];
      for (const language of args.languages) {
        if (language === 'en') continue;
        const fields = TRANSLATABLE_FIELDS.filter((f) => args.source[f].trim() !== '' && !args.existing.some((r) => r.language_code === language && r.field === f));
        if (fields.length === 0) continue;
        const result = await translator.translate(fields.map((f) => args.source[f].trim()), language);
        if (!result.ok) { failedLanguages.push(language); continue; }
        for (const [i, f] of fields.entries()) {
          const text = result.data[i];
          if (text === null || text === undefined) continue;
          const saved = await save(args.entity, args.id, f, language, text, 'machine');
          if (saved.ok && saved.data) written += 1;
          else if (!saved.ok) failedLanguages.push(language);
        }
      }
      return ok({ written, failedLanguages: [...new Set(failedLanguages)] });
    },
  };
};
export type TranslationsApi = ReturnType<typeof createTranslationsApi>;
