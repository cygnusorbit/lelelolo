import { describe, expect, it } from 'vitest';
import { needsTranslation } from './translate';

describe('needsTranslation', () => {
  it('English text is translated for Thai readers, not for English readers', () => {
    expect(needsTranslation('Fast aircon cleaning', 'th')).toBe(true);
    expect(needsTranslation('Fast aircon cleaning', 'en')).toBe(false);
  });
  it('Thai text is translated for English readers, not for Thai readers', () => {
    expect(needsTranslation('ล้างแอร์ด่วน', 'en')).toBe(true);
    expect(needsTranslation('ล้างแอร์ด่วน', 'th')).toBe(false);
  });
  it('mixed text counts as the language it has Thai letters in', () => {
    expect(needsTranslation('ร้าน Bangkok Clean', 'th')).toBe(false);
    expect(needsTranslation('ร้าน Bangkok Clean', 'en')).toBe(true);
  });
  it('numbers, emoji, one letter and very long text stay as typed', () => {
    expect(['123', '🙂🙂', 'A', 'x'.repeat(301)].map((t) => needsTranslation(t, 'th'))).toEqual([false, false, false, false]);
    expect(needsTranslation('Fast aircon cleaning', 'vi')).toBe(true);
  });
});
