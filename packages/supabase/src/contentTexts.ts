import type { SupabaseClient } from '@supabase/supabase-js';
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
  /** English is the base text; every other language, Thai included, is read from the translations (step 5d-1). */
  const needsLookup = (language: string): boolean => language !== 'en';
  return {
    async promoTexts(ids: readonly string[], language: string): Promise<ApiResult<Map<string, TranslatedTexts>>> {
      if (ids.length === 0 || !needsLookup(language)) return ok(new Map());
      return read('my_promo_translations', { p_ids: [...ids], p_language: language });
    },
    /** The disclaimers of categories in a language other than English. */
    async categoryTexts(ids: readonly string[], language: string): Promise<ApiResult<Map<string, TranslatedTexts>>> {
      if (ids.length === 0 || !needsLookup(language)) return ok(new Map());
      return read('my_category_disclaimers', { p_ids: [...ids], p_language: language });
    },
    /** Every category name in a language other than English. */
    async categoryNames(language: string): Promise<ApiResult<Map<string, TranslatedTexts>>> {
      if (language === 'en') return ok(new Map());
      return read('my_category_names', { p_language: language });
    },
    /** The name and benefits of every Member tier in a language other than English. */
    async tierTexts(language: string): Promise<ApiResult<Map<string, TranslatedTexts>>> {
      if (!needsLookup(language)) return ok(new Map());
      return read('my_tier_texts', { p_language: language });
    },
    /** Every badge name in a language other than English, found by badge id. */
    async badgeNames(language: string): Promise<ApiResult<Map<string, TranslatedTexts>>> {
      if (!needsLookup(language)) return ok(new Map());
      return read('my_badge_names', { p_language: language });
    },
    async noticeTexts(language: string): Promise<ApiResult<Map<string, TranslatedTexts>>> {
      if (!needsLookup(language)) return ok(new Map());
      return read('my_notice_translations', { p_language: language });
    },
  };
};
