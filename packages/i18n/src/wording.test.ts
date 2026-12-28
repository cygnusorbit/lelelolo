import { describe, expect, it } from 'vitest';
import { createTranslator, placeholdersMatch, placeholdersOf, syncWording, usableWording, wordingStorageKey, type WordingSource } from './index';

const memory = () => {
  const data = new Map<string, string>();
  return { data, getItem: async (k: string) => data.get(k) ?? null, setItem: async (k: string, v: string) => { data.set(k, v); } };
};
const withPlaceholder = 'team.finished'; // English: '{{count}} jobs finished'

describe('placeholders', () => {
  it('lists the names once, sorted', () => {
    expect(placeholdersOf('{{b}} and {{ a }} and {{b}}')).toEqual(['a', 'b']);
    expect(placeholdersOf('no placeholders')).toEqual([]);
  });
  it('a translation must keep exactly the English placeholders', () => {
    expect(placeholdersMatch('{{count}} jobs', 'xong {{count}} việc')).toBe(true);
    expect(placeholdersMatch('{{count}} jobs', 'xong việc')).toBe(false);
    expect(placeholdersMatch('{{count}} jobs', '{{n}} việc')).toBe(false);
    expect(placeholdersMatch('Hello', 'Xin chào {{x}}')).toBe(false);
  });
});

describe('usable wording', () => {
  it('keeps good texts and drops unknown keys, empty texts, non-text and wrong placeholders', () => {
    const out = usableWording({ 'common.refresh': 'Làm mới', 'not.a.key': 'x', 'orders.empty': '  ', 'orders.itemTitle': 5, [withPlaceholder]: 'xong việc' });
    expect(out).toEqual({ 'common.refresh': 'Làm mới' });
    expect(usableWording(null)).toEqual({});
    expect(usableWording('text')).toEqual({});
  });
});

describe('translator with added wording', () => {
  it('shows the added text, and English for every key without one', () => {
    const vi = createTranslator('vi', { 'common.refresh': 'Làm mới' });
    expect(vi('common.refresh')).toBe('Làm mới');
    expect(vi('orders.empty')).toBe(createTranslator('en')('orders.empty'));
  });
  it('fills in the placeholders of an added text', () => {
    const vi = createTranslator('vi', { [withPlaceholder]: 'xong {{count}} việc' });
    expect(vi(withPlaceholder, { count: 3 })).toBe('xong 3 việc');
  });
  it('an added text replaces the bundled Thai, other Thai keys stay', () => {
    const th = createTranslator('th', { 'common.refresh': 'โหลดใหม่' });
    expect(th('common.refresh')).toBe('โหลดใหม่');
    expect(th('orders.empty')).toBe(createTranslator('th')('orders.empty'));
  });
  it('a language with no added wording shows English', () => {
    expect(createTranslator('vi')('common.refresh')).toBe(createTranslator('en')('common.refresh'));
  });
});

describe('syncWording', () => {
  const source = (version: string | null, texts: Record<string, string> | null) => {
    const calls = { version: 0, texts: 0 };
    const s: WordingSource = { version: async () => { calls.version += 1; return version; }, texts: async () => { calls.texts += 1; return texts; } };
    return { s, calls };
  };
  const run = async (storage: ReturnType<typeof memory>, s: WordingSource, language = 'vi') => {
    const applied: Record<string, string>[] = [];
    await syncWording({ storage, source: s, language, apply: (t) => applied.push(t), cancelled: () => false });
    return applied;
  };

  it('downloads once, saves it, and does not download again while the version is the same', async () => {
    const storage = memory();
    const a = source('2-100', { 'common.refresh': 'Làm mới' });
    expect(await run(storage, a.s)).toEqual([{ 'common.refresh': 'Làm mới' }]);
    expect(storage.data.has(wordingStorageKey('vi'))).toBe(true);
    const b = source('2-100', { 'common.refresh': 'Khác' });
    expect(await run(storage, b.s)).toEqual([{ 'common.refresh': 'Làm mới' }]);
    expect(b.calls.texts).toBe(0);
  });
  it('downloads again when the version changed', async () => {
    const storage = memory();
    await run(storage, source('1-1', { 'common.refresh': 'Một' }).s);
    const applied = await run(storage, source('2-2', { 'common.refresh': 'Hai' }).s);
    expect(applied).toEqual([{ 'common.refresh': 'Một' }, { 'common.refresh': 'Hai' }]);
  });
  it('uses the saved copy when offline', async () => {
    const storage = memory();
    await run(storage, source('1-1', { 'common.refresh': 'Một' }).s);
    expect(await run(storage, source(null, null).s)).toEqual([{ 'common.refresh': 'Một' }]);
  });
  it('does nothing for English, and survives a failing source and storage', async () => {
    const a = source('1', { 'common.refresh': 'x' });
    expect(await run(memory(), a.s, 'en')).toEqual([]);
    expect(a.calls.version).toBe(0);
    const broken: WordingSource = { version: async () => { throw new Error('offline'); }, texts: async () => null };
    expect(await run(memory(), broken)).toEqual([]);
    const badStorage = { getItem: async () => { throw new Error('x'); }, setItem: async () => { throw new Error('x'); } };
    expect(await run(badStorage as never, source('1', { 'common.refresh': 'x' }).s)).toEqual([{ 'common.refresh': 'x' }]);
  });
  it('drops texts that would break a screen', async () => {
    const applied = await run(memory(), source('1', { 'common.refresh': 'ok', 'bad.key': 'x', [withPlaceholder]: 'no placeholder' }).s);
    expect(applied).toEqual([{ 'common.refresh': 'ok' }]);
  });
});
