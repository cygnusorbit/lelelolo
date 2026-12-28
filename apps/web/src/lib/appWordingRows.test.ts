import { describe, expect, it } from 'vitest';
import { batchesOf, buildRows, filterRows, isMissing, textProblem } from './appWordingRows';

const english = { 'b.two': 'Two {{n}}', 'a.one': 'One', 'c.three': 'Three' };

describe('app wording rows', () => {
  it('sorts by key and shows saved text over built-in text over nothing', () => {
    const rows = buildRows(english, { 'a.one': 'Một (built in)', 'c.three': 'Ba (built in)' }, [{ key: 'c.three', text: 'Ba (saved)', source: 'typed' }]);
    expect(rows.map((r) => r.key)).toEqual(['a.one', 'b.two', 'c.three']);
    expect(rows.map((r) => r.current)).toEqual(['Một (built in)', '', 'Ba (saved)']);
    expect(rows.map(isMissing)).toEqual([false, true, false]);
  });
  it('filters by what is typed in the search and by missing', () => {
    const rows = buildRows(english, null, [{ key: 'a.one', text: 'Xin chào', source: 'machine' }]);
    expect(filterRows(rows, { search: '', onlyMissing: true }).map((r) => r.key)).toEqual(['b.two', 'c.three']);
    expect(filterRows(rows, { search: 'THREE', onlyMissing: false }).map((r) => r.key)).toEqual(['c.three']);
    expect(filterRows(rows, { search: 'xin', onlyMissing: false }).map((r) => r.key)).toEqual(['a.one']);
    expect(filterRows(rows, { search: 'b.t', onlyMissing: true }).map((r) => r.key)).toEqual(['b.two']);
  });
  it('splits into batches', () => {
    expect(batchesOf([1, 2, 3, 4, 5], 2)).toEqual([[1, 2], [3, 4], [5]]);
    expect(batchesOf([], 20)).toEqual([]);
  });
  it('refuses a text that is empty, too long or changes the placeholders', () => {
    expect(textProblem('Two {{n}}', 'Hai {{n}}')).toBeNull();
    expect(textProblem('Two {{n}}', 'Hai')).toContain('placeholders');
    expect(textProblem('Two', '  ')).toContain('Write');
    expect(textProblem('Two', 'x'.repeat(501))).toContain('500');
  });
});
