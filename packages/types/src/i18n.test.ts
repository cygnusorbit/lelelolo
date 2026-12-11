import { afterEach, describe, expect, it } from 'vitest';
import { createTranslator, setActiveTranslator } from '@lelelolo/i18n';
import { formatDay, friendlyOrderError, paymentLabel, requestStatusText, statusLabel, vendorActions } from './index';

const THAI = /[฀-๿]/;
const inThai = () => setActiveTranslator('th', createTranslator('th'));
afterEach(() => setActiveTranslator('en', createTranslator('en')));

describe('shared wording follows the language', () => {
  it('order status, payment and provider buttons switch to Thai and back', () => {
    expect(statusLabel.on_the_way).toBe('On the way');
    inThai();
    expect(statusLabel.on_the_way).toMatch(THAI);
    expect(Object.values(statusLabel).every((s) => THAI.test(s))).toBe(true);
    expect(paymentLabel.promptpay).toBe('พร้อมเพย์');
    expect(vendorActions('accepted', 0).every((a) => THAI.test(a.label))).toBe(true);
    expect(vendorActions('started', 0)[0]?.blockedReason).toMatch(THAI);
    setActiveTranslator('en', createTranslator('en'));
    expect(vendorActions('started', 0)[0]?.blockedReason).toBe('Add a proof photo first');
  });
  it('server errors become Thai sentences, and unknown ones a Thai generic sentence', () => {
    expect(friendlyOrderError('already booked')).toBe('That time was just taken. Please pick another time');
    inThai();
    expect(friendlyOrderError('already booked')).toMatch(THAI);
    expect(friendlyOrderError('no such thing xyz')).toBe('เกิดข้อผิดพลาด กรุณาลองอีกครั้ง');
    expect(friendlyOrderError('shop is not ready: add your profile photo')).toBe('เพิ่มรูปโปรไฟล์ของคุณก่อนส่งขออนุมัติ');
  });
  it('request status and calendar day names follow the language', () => {
    const open = { status: 'open', expiresAtMs: 2_000 } as const;
    expect(requestStatusText(open, 1_000)).toBe('Looking nearby');
    expect(formatDay({ year: 2026, month: 12, day: 11 })).toBe('Fri 11 Dec');
    inThai();
    expect(requestStatusText(open, 1_000)).toMatch(THAI);
    expect(formatDay({ year: 2026, month: 12, day: 11 })).toBe('ศ. 11 ธ.ค.');
  });
});
