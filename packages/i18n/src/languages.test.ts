import { afterEach, describe, expect, it } from 'vitest';
import { createTranslator, getContentLanguage, isLanguageCode, loadSavedLanguage, resolveLocale, saveLocale, setActiveTranslator, wordingLocale } from './index';

const memory = () => {
  const data = new Map<string, string>();
  return { getItem: async (k: string) => data.get(k) ?? null, setItem: async (k: string, v: string) => { data.set(k, v); } };
};
afterEach(() => setActiveTranslator('en', createTranslator('en')));

describe('any language', () => {
  it('knows what a language code looks like', () => {
    for (const ok of ['en', 'th', 'vi', 'fil', 'zh-Hant']) expect(isLanguageCode(ok)).toBe(true);
    for (const bad of ['', 'E', 'english', 'vi_VN', 'zh-', null, 3]) expect(isLanguageCode(bad)).toBe(false);
  });
  it('shows the wording it has, and English for every other language', () => {
    expect(wordingLocale('th')).toBe('th');
    expect(wordingLocale('en')).toBe('en');
    expect(wordingLocale('vi')).toBe('en');
  });
  it('the saved language wins over the phone unless the phone setting changed', () => {
    expect(resolveLocale({ saved: 'vi', lastPhone: 'en', phone: 'en' })).toBe('vi');
    expect(resolveLocale({ saved: 'vi', lastPhone: 'en', phone: 'th' })).toBe('th');
    expect(resolveLocale({ saved: null, lastPhone: null, phone: 'th' })).toBe('th');
  });
  it('remembers any language and ignores a saved value that is not a code', async () => {
    const storage = memory();
    await saveLocale(storage, 'vi');
    expect(await loadSavedLanguage(storage)).toBe('vi');
    await storage.setItem('lelelolo.locale', 'Vietnamese!');
    expect(await loadSavedLanguage(storage)).toBeNull();
  });
  it('shared code reads the language for typed content, while the wording stays English', () => {
    setActiveTranslator('en', createTranslator('en'), 'vi');
    expect(getContentLanguage()).toBe('vi');
    setActiveTranslator('th', createTranslator('th'));
    expect(getContentLanguage()).toBe('th');
  });
});
