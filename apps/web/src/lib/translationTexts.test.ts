import { describe, expect, it } from 'vitest';
import { existingRows, extraWrites, mergeLoaded, onlyFields, textOf, tooLongProblem, withText, type Texts } from './translationTexts';

describe('translation texts', () => {
  it('sets one field and keeps the other', () => {
    const t = withText(withText({}, 'vi', 'title', 'Xin chào'), 'vi', 'body', 'Nội dung');
    expect(textOf(t, 'vi', 'title')).toBe('Xin chào');
    expect(textOf(t, 'vi', 'body')).toBe('Nội dung');
    expect(textOf(t, 'ja', 'title')).toBe('');
  });
  it('loading never replaces what the person typed', () => {
    const typed: Texts = withText({}, 'vi', 'title', 'typed');
    const merged = mergeLoaded(typed, [{ field: 'title', language_code: 'vi', text_value: 'loaded', source: 'typed' }, { field: 'body', language_code: 'vi', text_value: 'loaded body', source: 'machine' }]);
    expect(textOf(merged, 'vi', 'title')).toBe('typed');
    expect(textOf(merged, 'vi', 'body')).toBe('loaded body');
  });
  it('extra writes skip English and empty texts, include Thai, and trim', () => {
    let t: Texts = withText({}, 'th', 'title', 'ไทย');
    t = withText(t, 'en', 'title', 'English');
    t = withText(t, 'vi', 'title', '  Xin chào ');
    t = withText(t, 'vi', 'body', '   ');
    expect(extraWrites(t)).toEqual([{ language: 'th', field: 'title', text: 'ไทย' }, { language: 'vi', field: 'title', text: 'Xin chào' }]);
  });
  it('existing rows list only the filled places', () => {
    const rows = existingRows(withText(withText({}, 'vi', 'title', 'a'), 'th', 'body', ''));
    expect(rows.map((r) => `${r.language_code}.${r.field}`)).toEqual(['vi.title']);
  });
  it('names the first text over its limit', () => {
    const t = withText({}, 'vi', 'title', 'x'.repeat(61));
    expect(tooLongProblem(t, (f) => (f === 'title' ? 60 : 160))).toBe('The title in vi is longer than 60 characters.');
    expect(tooLongProblem(withText({}, 'vi', 'title', 'ok'), () => 60)).toBeNull();
  });
  it('writes every language as a translation, and keeps one field apart from the other', () => {
    const t: Texts = { th: { title: 'ชื่อ', body: 'ข้อความ' }, vi: { title: 'Tên', body: 'Lưu ý' } };
    expect(extraWrites(t).map((w) => `${w.language}:${w.field}`)).toEqual(['th:title', 'th:body', 'vi:title', 'vi:body']);
    expect(extraWrites(onlyFields(t, ['title'])).map((w) => `${w.language}:${w.field}`)).toEqual(['th:title', 'vi:title']);
    expect(onlyFields(t, ['body']).vi).toEqual({ title: '', body: 'Lưu ý' });
  });
});
