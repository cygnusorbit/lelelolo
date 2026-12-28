import { describe, expect, it } from 'vitest';
import { placeholdersOf as appPlaceholders, placeholdersMatch as appMatch } from '@lelelolo/i18n';
import { APP_WORDING_LIMITS, appWordingSystemPrompt, checkedTranslations, parseAppWordingAnswer, parseAppWordingBody, placeholdersMatch, placeholdersOf } from '../../../supabase/functions/_shared/appWording';
import { APP_WORDING_BATCH } from '@lelelolo/supabase';

describe('translate-app-wording helpers', () => {
  it('takes the same batch size as the website page', () => { expect(APP_WORDING_LIMITS.maxItems).toBe(APP_WORDING_BATCH); });
  it('finds placeholders the same way as the apps do', () => {
    for (const text of ['{{count}} jobs', '{{b}} {{ a }} {{b}}', 'plain', '{{a.b}}']) expect(placeholdersOf(text)).toEqual(appPlaceholders(text));
    expect(placeholdersMatch('{{n}} x', '{{n}} y')).toBe(appMatch('{{n}} x', '{{n}} y'));
    expect(placeholdersMatch('{{n}} x', 'y')).toBe(appMatch('{{n}} x', 'y'));
  });
  it('accepts a good body and refuses bad ones', () => {
    expect(parseAppWordingBody({ items: [{ key: 'a.b', text: 'Hi' }], target: 'vi' })).toEqual({ ok: true, items: [{ key: 'a.b', text: 'Hi' }], target: 'vi' });
    expect(parseAppWordingBody({ items: [{ key: 'a.b', text: 'Hi' }], target: 'en' }).ok).toBe(false);
    expect(parseAppWordingBody({ items: [{ key: 'a.b', text: 'Hi' }], target: 'FR!' }).ok).toBe(false);
    expect(parseAppWordingBody({ items: [], target: 'vi' }).ok).toBe(false);
    expect(parseAppWordingBody({ items: Array(21).fill({ key: 'a', text: 'x' }), target: 'vi' }).ok).toBe(false);
    expect(parseAppWordingBody({ items: [{ key: 'bad key', text: 'x' }], target: 'vi' }).ok).toBe(false);
    expect(parseAppWordingBody({ items: [{ key: 'a', text: ' ' }], target: 'vi' }).ok).toBe(false);
    expect(parseAppWordingBody({ items: [{ key: 'a', text: 'x'.repeat(301) }], target: 'vi' }).ok).toBe(false);
    expect(parseAppWordingBody({ items: [{ key: 'a' }], target: 'vi' }).ok).toBe(false);
    expect(parseAppWordingBody(null).ok).toBe(false);
  });
  it('names the language and tells the model to keep placeholders', () => {
    const prompt = appWordingSystemPrompt('Vietnamese');
    expect(prompt).toContain('Vietnamese');
    expect(prompt).toContain('{{placeholder}}');
  });
  it('reads a model answer of the right size, with or without code fences', () => {
    expect(parseAppWordingAnswer('["a","b"]', 2)).toEqual(['a', 'b']);
    expect(parseAppWordingAnswer('```json\n["a"]\n```', 1)).toEqual(['a']);
    expect(parseAppWordingAnswer('["a"]', 2)).toBeNull();
    expect(parseAppWordingAnswer('[1]', 1)).toBeNull();
    expect(parseAppWordingAnswer('not json', 1)).toBeNull();
  });
  it('gives null for a translation that lost, added or renamed a placeholder, or is empty', () => {
    const items = [{ key: 'a', text: '{{count}} jobs' }, { key: 'b', text: 'Hello' }, { key: 'c', text: '{{n}} left' }, { key: 'd', text: 'Bye' }];
    expect(checkedTranslations(items, ['xong {{count}} việc', 'Xin chào {{x}}', '{{m}} còn', '  '])).toEqual(['xong {{count}} việc', null, null, null]);
  });
});
