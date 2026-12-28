import { describe, expect, it } from 'vitest';
import { buildRows, englishProblem, filterRows, isMissing, textProblem, valuesOf } from './messageTemplateRows';

const templates = [
  { key: 'b.two', titleEn: 'Two {shop}', bodyEn: 'Body {place}' },
  { key: 'a.one', titleEn: 'One', bodyEn: '' },
];

describe('message template rows', () => {
  it('sorts by key and pairs each message with the saved text of the language', () => {
    const rows = buildRows(templates, [{ key: 'b.two', title: 'Hai {shop}', body: '{place}', source: 'typed' }]);
    expect(rows.map((r) => r.key)).toEqual(['a.one', 'b.two']);
    expect(rows.map(isMissing)).toEqual([true, false]);
  });
  it('filters by search and by missing', () => {
    const rows = buildRows(templates, [{ key: 'a.one', title: 'Một', body: '', source: 'machine' }]);
    expect(filterRows(rows, { search: '', onlyMissing: true }).map((r) => r.key)).toEqual(['b.two']);
    expect(filterRows(rows, { search: 'MỘT', onlyMissing: false }).map((r) => r.key)).toEqual(['a.one']);
    expect(filterRows(rows, { search: 'place', onlyMissing: false }).map((r) => r.key)).toEqual(['b.two']);
  });
  it('reads the {values} of a text once each', () => {
    expect(valuesOf('Hi {shop}, {place} {shop}')).toEqual(['place', 'shop']);
    expect(valuesOf('No values')).toEqual([]);
  });
  it('refuses a language text that is empty, too long or changes the {values}', () => {
    const en = templates[0]!;
    expect(textProblem(en, 'Hai {shop}', '{place}')).toBeNull();
    expect(textProblem(en, '', '{place}')).toMatch(/title/);
    expect(textProblem(en, 'x'.repeat(121), '{shop}{place}')).toMatch(/120/);
    expect(textProblem(en, 'Hai {shop}', 'y'.repeat(301))).toMatch(/300/);
    expect(textProblem(en, 'Hai', '{place}')).toMatch(/values/);
    expect(textProblem(en, 'Hai {shop} {extra}', '{place}')).toMatch(/values/);
  });
  it('lets the English text change its words but not its {values}', () => {
    const en = templates[0]!;
    expect(englishProblem(en, 'Second {shop}', 'Text {place}')).toBeNull();
    expect(englishProblem(en, 'Second', 'Text {place}')).toMatch(/values/);
    expect(englishProblem(en, ' ', 'Text')).toMatch(/title/);
  });
});
