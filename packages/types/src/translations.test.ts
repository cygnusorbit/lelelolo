import { describe, expect, it } from 'vitest';
import { LanguageRowSchema, languageProgress, toLanguageOption, translationLimit, type LanguageOption, type TranslationRow } from './translations';

const L = (code: string): LanguageOption => ({ code, nameEn: code, nativeName: code, rightToLeft: false });
const R = (field: 'title' | 'body', language_code: string): TranslationRow => ({ field, language_code, text_value: 'x', source: 'typed' });

describe('translations', () => {
  it('limits follow the database', () => {
    expect([translationLimit('promo', 'title'), translationLimit('promo', 'body'), translationLimit('notice', 'title'), translationLimit('notice', 'body')]).toEqual([60, 160, 60, 300]);
  });
  it('reads a language row and refuses a bad code', () => {
    const row = { code: 'zh-Hant', name_en: 'Chinese', native_name: '中文', right_to_left: false, position: 5 };
    expect(toLanguageOption(LanguageRowSchema.parse(row))).toEqual({ code: 'zh-Hant', nameEn: 'Chinese', nativeName: '中文', rightToLeft: false });
    expect(LanguageRowSchema.safeParse({ ...row, code: 'ZH!' }).success).toBe(false);
  });
  it('counts the languages with every needed field written, ignoring English and an empty body', () => {
    const langs = [L('en'), L('th'), L('vi'), L('ar')];
    const base = { title: 'Hello', body: '' };
    expect(languageProgress(langs, [R('title', 'th'), R('title', 'vi')], base)).toEqual({ done: 2, total: 3, missing: ['ar'] });
    const withBody = { title: 'Hello', body: 'More' };
    expect(languageProgress(langs, [R('title', 'th'), R('body', 'th'), R('title', 'vi')], withBody)).toEqual({ done: 1, total: 3, missing: ['vi', 'ar'] });
  });
});
