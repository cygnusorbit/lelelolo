import { afterEach, describe, expect, it } from 'vitest';
import { createTranslator, setActiveTranslator } from '@lelelolo/i18n';
import { NotificationRowSchema, feedbackProblem, friendlyOrderError, messageKeyOf, reportReasonLabel, toNotificationView, unreadCount } from './index';

const THAI = /[฀-๿]/;
afterEach(() => setActiveTranslator('en', createTranslator('en')));
const ID = '123e4567-e89b-12d3-a456-426614174001';
const row = (over: Record<string, unknown> = {}) => ({ id: ID, kind: 'orders', title: 'Order accepted', body: '', data: { orderId: ID }, read_at: null, created_at: '2026-12-11T03:00:00Z', ...over });

describe('notifications', () => {
  it('a message template text wins over the stored text, and without one the stored text shows', () => {
    const r = NotificationRowSchema.parse(row({ data: { messageKey: 'order.accepted' } }));
    expect(messageKeyOf(r)).toBe('order.accepted');
    expect(messageKeyOf(NotificationRowSchema.parse(row()))).toBeNull();
    expect(toNotificationView(r, undefined, 'vi', { title: 'Đã nhận', body: 'Xong' })).toMatchObject({ title: 'Đã nhận', body: 'Xong' });
    expect(toNotificationView(r, undefined, 'vi')).toMatchObject({ title: 'Order accepted', body: '' });
    expect(toNotificationView(r, undefined, 'th', { title: 'ข', body: '' })).toMatchObject({ title: 'ข', body: '' });
  });
  it('reads English by default and the translated text on a Thai phone, and finds the order to open', () => {
    const en = toNotificationView(NotificationRowSchema.parse(row()));
    expect(en).toMatchObject({ title: 'Order accepted', orderId: ID, conversationId: null, read: false });
    setActiveTranslator('th', createTranslator('th'));
    expect(toNotificationView(NotificationRowSchema.parse(row()), { title: 'ผู้ให้บริการรับคำสั่งแล้ว' }, 'th').title).toMatch(THAI);
  });
  it('falls back to English when there is no Thai text, and ignores ids that are not ids', () => {
    setActiveTranslator('th', createTranslator('th'));
    const v = toNotificationView(NotificationRowSchema.parse(row({ data: { orderId: 'x; drop table', conversationId: ID } })));
    expect(v).toMatchObject({ title: 'Order accepted', orderId: null, conversationId: ID });
  });
  it('counts unread', () => {
    const items = [row(), row({ read_at: '2026-12-11T04:00:00Z' }), row()].map((r) => toNotificationView(NotificationRowSchema.parse(r)));
    expect(unreadCount(items)).toBe(2);
  });
  it('rejects a kind we do not know', () => {
    expect(NotificationRowSchema.safeParse(row({ kind: 'sms' })).success).toBe(false);
  });
});

describe('feedback and wording', () => {
  it('checks the message', () => {
    expect(feedbackProblem('   ')).toBe('err.msgEmpty');
    expect(feedbackProblem('x'.repeat(2001))).toBe('err.msgLong');
    expect(feedbackProblem('Hello')).toBeNull();
  });
  it('report reasons and new server errors are readable in both languages', () => {
    const errors = ['you cannot message this person', 'the message is empty', 'the message is too long', 'too many messages, try again later', 'you cannot block yourself', 'you cannot report yourself', 'target not found'];
    for (const e of errors) expect(friendlyOrderError(e)).not.toBe(friendlyOrderError('zzz unknown'));
    expect(reportReasonLabel.unsafe).toBe('Unsafe');
    setActiveTranslator('th', createTranslator('th'));
    for (const e of errors) expect(friendlyOrderError(e)).toMatch(THAI);
    expect(Object.values(reportReasonLabel).every((s) => THAI.test(s))).toBe(true);
  });
});
