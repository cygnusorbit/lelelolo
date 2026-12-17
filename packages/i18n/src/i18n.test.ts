import { describe, expect, it, vi } from 'vitest';
import { allMessages, createTranslator, isLocale, mayApplyCountryDefault, languageName, loadPhoneLocale, loadSavedLocale, LOCALE_KEY, pickLocale, resolveLocale, saveLocale, savePhoneLocale, type TranslationKey } from './index';

const keys = Object.keys(allMessages.en) as TranslationKey[];
const placeholders = (text: string) => [...text.matchAll(/\{\{\s*(\w+)\s*\}\}/g)].map((m) => m[1]).sort();
const THAI = /[฀-๿]/;

describe('country default language', () => {
  it('applies only when the person never picked a language and the phone setting did not change', () => {
    expect(mayApplyCountryDefault({ chosen: false, phoneChanged: false })).toBe(true);
    expect(mayApplyCountryDefault({ chosen: true, phoneChanged: false })).toBe(false);
    expect(mayApplyCountryDefault({ chosen: false, phoneChanged: true })).toBe(false);
  });
});

describe('message catalogs', () => {
  it('Thai has exactly the same keys as English', () => {
    expect(Object.keys(allMessages.th).sort()).toEqual([...keys].sort());
  });
  it('no message is empty, and every Thai message is written in Thai script', () => {
    for (const key of keys) {
      expect(allMessages.en[key].trim(), `en ${key}`).not.toBe('');
      expect(allMessages.th[key], `th ${key}`).toMatch(THAI);
    }
  });
  it('both languages use the same {{placeholders}}', () => {
    for (const key of keys) expect(placeholders(allMessages.th[key]), key).toEqual(placeholders(allMessages.en[key]));
  });
});

describe('translator', () => {
  it('speaks each language and fills placeholders', () => {
    expect(createTranslator('en')('orders.empty')).toBe('You have no orders yet.');
    expect(createTranslator('th')('orders.empty')).toBe(allMessages.th['orders.empty']);
    const tt = createTranslator('en');
    expect(tt('orders.itemTitle', { name: 'x' })).toBe('Order');
  });
  it('falls back to English, never to the raw key, when a Thai message is missing', () => {
    const translate = createTranslator('th');
    const original = allMessages.th['orders.empty'];
    delete (allMessages.th as Record<string, string>)['orders.empty'];
    try { expect(createTranslator('th')('orders.empty')).toBe('You have no orders yet.'); } finally { (allMessages.th as Record<string, string>)['orders.empty'] = original; }
    expect(translate('orders.empty')).toBe(original);
  });
});

describe('language choice', () => {
  it('picks Thai only for Thai phones', () => {
    expect(['th-TH', 'TH', 'th', 'en-US', 'fr', '', null, undefined].map(pickLocale)).toEqual(['th', 'th', 'th', 'en', 'en', 'en', 'en', 'en']);
    expect([isLocale('th'), isLocale('en'), isLocale('xx'), isLocale(null)]).toEqual([true, true, false, false]);
  });
  it('remembers the choice and ignores junk or a broken store', async () => {
    const store = new Map<string, string>();
    const storage = { getItem: async (k: string) => store.get(k) ?? null, setItem: async (k: string, v: string) => { store.set(k, v); } };
    expect(await loadSavedLocale(storage)).toBeNull();
    await saveLocale(storage, 'th');
    expect(store.get(LOCALE_KEY)).toBe('th');
    expect(await loadSavedLocale(storage)).toBe('th');
    store.set(LOCALE_KEY, 'klingon');
    expect(await loadSavedLocale(storage)).toBeNull();
    const broken = { getItem: vi.fn(async () => { throw new Error('disk'); }), setItem: vi.fn(async () => { throw new Error('disk'); }) };
    expect(await loadSavedLocale(broken)).toBeNull();
    await expect(saveLocale(broken, 'en')).resolves.toBeUndefined();
  });
});

describe('which language the app opens in', () => {
  it('the phone wins when its language changed since the last start', () => {
    expect(resolveLocale({ saved: 'en', lastPhone: 'en', phone: 'th' })).toBe('th');
    expect(resolveLocale({ saved: 'th', lastPhone: 'th', phone: 'en' })).toBe('en');
  });
  it('otherwise the saved choice, then the phone', () => {
    expect(resolveLocale({ saved: 'th', lastPhone: 'en', phone: 'en' })).toBe('th');
    expect(resolveLocale({ saved: null, lastPhone: 'en', phone: 'en' })).toBe('en');
    expect(resolveLocale({ saved: null, lastPhone: null, phone: 'th' })).toBe('th');
  });
  it('the first start after the rule was added keeps an earlier saved choice', () => {
    expect(resolveLocale({ saved: 'th', lastPhone: null, phone: 'en' })).toBe('th');
  });
  it('remembers the phone language and names languages in themselves', async () => {
    const mem = new Map<string, string>();
    const storage = { getItem: async (k: string) => mem.get(k) ?? null, setItem: async (k: string, v: string) => { mem.set(k, v); }, removeItem: async (k: string) => { mem.delete(k); } };
    expect(await loadPhoneLocale(storage)).toBeNull();
    await savePhoneLocale(storage, 'th');
    expect(await loadPhoneLocale(storage)).toBe('th');
    expect([languageName('en'), languageName('th')]).toEqual(['English', 'ไทย']);
  });
});
