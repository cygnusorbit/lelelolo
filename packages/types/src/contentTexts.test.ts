import { describe, expect, it } from 'vitest';
import { NotificationRowSchema, groupTranslatedTexts, nameFrom, noticeIdOf, toNotificationView, toPromoView, translatedFor, type PromoRow } from './index';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const promo: PromoRow = { id: ID, franchise_id: null, title_en: 'Hi', body_en: 'Body', action: 'rewards', category_id: null, starts_at: '2026-12-01T00:00:00Z', ends_at: null, sort_order: 0, active: true, placement: 'promo' };

describe('translated texts', () => {
  it('groups rows by item and field', () => {
    const map = groupTranslatedTexts([{ entity_id: ID, field: 'title', text_value: 'Xin chào' }, { entity_id: ID, field: 'body', text_value: 'Nội dung' }]);
    expect(map.get(ID)).toEqual({ title: 'Xin chào', body: 'Nội dung' });
  });
  it('English never uses translated texts; every other language, Thai included, does', () => {
    expect(translatedFor('en', { title: 'x' })).toBeUndefined();
    expect(translatedFor('th', { title: 'x' })).toEqual({ title: 'x' });
    expect(translatedFor('vi', { title: 'x' })).toEqual({ title: 'x' });
  });
  it('a promo shows the translation per field and falls back to English for what is missing', () => {
    expect(toPromoView(promo, { title: 'Xin chào' }, 'vi')).toMatchObject({ title: 'Xin chào', body: 'Body' });
    expect(toPromoView(promo, undefined, 'vi')).toMatchObject({ title: 'Hi', body: 'Body' });
    expect(toPromoView(promo, { title: 'สวัสดีจากคำแปล' }, 'th').title).toBe('สวัสดีจากคำแปล');
    expect(toPromoView(promo, undefined, 'th')).toMatchObject({ title: 'Hi' });
    expect(toPromoView(promo, { title: 'Xin chào' }, 'en').title).toBe('Hi');
  });
  it('a notification shows the translation of its notice, or English', () => {
    const row = NotificationRowSchema.parse({ id: ID, kind: 'promotions', title: 'Hello', body: 'Body', data: { noticeId: ID }, read_at: null, created_at: '2026-12-11T03:00:00Z' });
    expect(noticeIdOf(row)).toBe(ID);
    expect(toNotificationView(row, { title: 'Xin chào' }, 'vi')).toMatchObject({ title: 'Xin chào', body: 'Body' });
    expect(toNotificationView(row, undefined, 'vi').title).toBe('Hello');
    expect(toNotificationView(row, { title: 'สวัสดี' }, 'th').title).toBe('สวัสดี');
  });
});

describe('category names', () => {
  it('shows the translated name, and the English name when there is none or it is blank', () => {
    expect(nameFrom('Plumbing', { title: 'Ống nước' })).toBe('Ống nước');
    expect(nameFrom('Plumbing', undefined)).toBe('Plumbing');
    expect(nameFrom('Plumbing', { body: 'x' })).toBe('Plumbing');
    expect(nameFrom('Plumbing', { title: '  ' })).toBe('Plumbing');
  });
});
