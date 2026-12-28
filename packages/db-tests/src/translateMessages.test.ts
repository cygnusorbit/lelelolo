import { describe, expect, it } from 'vitest';
import { MESSAGE_LIMITS, checkedMessages, flatten, messageSystemPrompt, parseMessageBody, valuesOf } from '../../../supabase/functions/_shared/messageTemplates';
import { MESSAGE_TRANSLATE_BATCH } from '@lelelolo/supabase';
import { valuesOf as pageValuesOf } from '../../../apps/web/src/lib/messageTemplateRows';

const item = (key: string, title: string, body = '') => ({ key, title, body });

describe('translate-messages helpers', () => {
  it('takes the same batch size as the website page, and finds {values} the same way as the page', () => {
    expect(MESSAGE_LIMITS.maxItems).toBe(MESSAGE_TRANSLATE_BATCH);
    for (const text of ['Hi {shop}, {place} {shop}', 'plain', '{a}{b}', '{{x}}']) expect(valuesOf(text)).toEqual(pageValuesOf(text));
  });
  it('accepts a good body and refuses bad ones', () => {
    expect(parseMessageBody({ items: [{ key: 'order.accepted', title: 'Hi', body: 'x' }], target: 'vi' })).toEqual({ ok: true, items: [item('order.accepted', 'Hi', 'x')], target: 'vi' });
    expect(parseMessageBody({ items: [{ key: 'a.b', title: 'Hi' }], target: 'vi' })).toMatchObject({ ok: true, items: [item('a.b', 'Hi', '')] });
    for (const bad of [
      { items: [{ key: 'a', title: 'Hi' }], target: 'en' }, { items: [{ key: 'a', title: 'Hi' }], target: 'FR!' }, { items: [], target: 'vi' },
      { items: Array(21).fill({ key: 'a', title: 'x' }), target: 'vi' }, { items: [{ key: 'Bad Key', title: 'x' }], target: 'vi' }, { items: [{ key: 'a', title: ' ' }], target: 'vi' },
      { items: [{ key: 'a', title: 'x'.repeat(121) }], target: 'vi' }, { items: [{ key: 'a', title: 'x', body: 'y'.repeat(301) }], target: 'vi' }, { items: [{ key: 'a', title: 'x', body: 5 }], target: 'vi' }, null,
    ]) expect(parseMessageBody(bad).ok).toBe(false);
  });
  it('names the language and tells the model to keep the {values}', () => {
    const prompt = messageSystemPrompt('Vietnamese');
    expect(prompt).toContain('Vietnamese');
    expect(prompt).toContain('{value}');
  });
  it('sends the title, then the text when there is one, and reads the answer back in order', () => {
    const items = [item('a', 'Order {n}', 'Body {shop}'), item('b', 'Only title'), item('c', 'Third', 'Text')];
    expect(flatten(items)).toEqual(['Order {n}', 'Body {shop}', 'Only title', 'Third', 'Text']);
    expect(checkedMessages(items, ['Đơn {n}', 'Nội dung {shop}', 'Chỉ tiêu đề', 'Thứ ba', 'Văn bản'])).toEqual([{ title: 'Đơn {n}', body: 'Nội dung {shop}' }, { title: 'Chỉ tiêu đề', body: '' }, { title: 'Thứ ba', body: 'Văn bản' }]);
  });
  it('gives null for a message that lost or changed a {value}, is empty or is too long, and keeps the others', () => {
    const items = [item('a', 'Order {n}', 'Body'), item('b', 'Fine', 'Ok')];
    expect(checkedMessages(items, ['Đơn', 'Nội dung', 'Tốt', 'Được'])).toEqual([null, { title: 'Tốt', body: 'Được' }]);
    expect(checkedMessages(items, ['Đơn {n} {x}', 'Nội dung', 'Tốt', 'Được'])[0]).toBeNull();
    expect(checkedMessages(items, ['Đơn {n}', ' ', 'Tốt', 'Được'])[0]).toBeNull();
    expect(checkedMessages(items, ['Đơn {n}', 'Nội dung', 'x'.repeat(121), 'Được'])[1]).toBeNull();
    expect(checkedMessages(items, ['Đơn {n}', 'Nội dung', 'Tốt', 'y'.repeat(301)])[1]).toBeNull();
  });
});
