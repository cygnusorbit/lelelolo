import { describe, expect, it } from 'vitest';
import { setCountrySettings } from '@lelelolo/types';
import { parseMoney, minorToMajor } from './money';

setCountrySettings({ code: 'TH', currency: 'THB', language: 'th', timeZone: 'Asia/Bangkok', phoneCode: '+66', dateFormat: 'dmy', distanceUnit: 'km' });
import { isValidOtp, toE164 } from './phone';
import { canGoOnline, OfferDraftSchema, publishBlockers, shouldGoOffline, type ShopDraft } from './shop';
import { addMinutes, closeDay, copyDayToAll, isValidSlot, normalizeSlots, openDay, setDay, slotsForDay } from './schedule';
import { isAvailableNow } from '@lelelolo/types';

describe('toE164', () => {
  it('handles local Thai, international and spaced formats', () => {
    expect(toE164('081 234 5678')).toBe('+66812345678');
    expect(toE164('+66 81-234-5678')).toBe('+66812345678');
    expect(toE164('0066812345678')).toBe('+66812345678');
    expect(toE164('66812345678')).toBe('+66812345678');
    expect(toE164('+1 415 555 2671')).toBe('+14155552671');
  });
  it('rejects empty, too short and too long input', () => {
    expect(toE164('')).toBeNull();
    expect(toE164('abc')).toBeNull();
    expect(toE164('12')).toBeNull();
    expect(toE164('+1234567890123456')).toBeNull();
  });
  it('accepts only 6-digit codes', () => {
    expect(isValidOtp('123456')).toBe(true);
    expect(isValidOtp(' 123456 ')).toBe(true);
    expect(isValidOtp('12345')).toBe(false);
    expect(isValidOtp('12345a')).toBe(false);
  });
});

describe('money', () => {
  it('parses baht to satang exactly', () => {
    expect(parseMoney('350')).toBe(35000);
    expect(parseMoney('350.5')).toBe(35050);
    expect(parseMoney('1,200.05')).toBe(120005);
    expect(parseMoney('฿99')).toBe(9900);
    expect(parseMoney('0.1')).toBe(10);
  });
  it('rejects junk and negatives', () => {
    for (const bad of ['', 'abc', '-5', '1.234', '1..2', '12 34 x']) expect(parseMoney(bad), bad).toBeNull();
  });
  it('formats satang back to baht', () => {
    expect(minorToMajor(35000)).toBe('350');
    expect(minorToMajor(35050)).toBe('350.50');
    expect(minorToMajor(120000)).toBe('1,200');
  });
});

describe('schedule', () => {
  it('validates slots', () => {
    expect(isValidSlot({ weekday: 1, start: '09:00', end: '17:00' })).toBe(true);
    expect(isValidSlot({ weekday: 1, start: '17:00', end: '09:00' })).toBe(false);
    expect(isValidSlot({ weekday: 7, start: '09:00', end: '17:00' })).toBe(false);
    expect(isValidSlot({ weekday: 1, start: '9:00', end: '17:00' })).toBe(false);
    expect(isValidSlot({ weekday: 1, start: '09:00', end: '24:00' })).toBe(false);
  });
  it('merges overlapping and touching slots and drops invalid ones', () => {
    const out = normalizeSlots([
      { weekday: 1, start: '13:00', end: '17:00' },
      { weekday: 1, start: '09:00', end: '13:00' },
      { weekday: 1, start: '16:00', end: '18:00' },
      { weekday: 2, start: '10:00', end: '09:00' },
    ]);
    expect(out).toEqual([{ weekday: 1, start: '09:00', end: '18:00' }]);
  });
  it('keeps a lunch break as two slots', () => {
    expect(normalizeSlots([{ weekday: 3, start: '09:00', end: '12:00' }, { weekday: 3, start: '13:00', end: '17:00' }])).toHaveLength(2);
  });
  it('opens, closes and copies days', () => {
    let s = openDay([], 1);
    expect(slotsForDay(s, 1)).toEqual([{ weekday: 1, start: '09:00', end: '17:00' }]);
    expect(openDay(s, 1)).toEqual(s);
    expect(closeDay(s, 1)).toEqual([]);
    s = copyDayToAll(s, 1);
    expect(s).toHaveLength(7);
    expect(setDay(s, 0, [])).toHaveLength(6);
  });
  it('feeds "available now" correctly', () => {
    const s = openDay([], 1);
    expect(isAvailableNow(true, s, { weekday: 1, minutes: 9 * 60 })).toBe(true);
    expect(isAvailableNow(true, s, { weekday: 1, minutes: 17 * 60 })).toBe(false);
    expect(isAvailableNow(true, closeDay(s, 1), { weekday: 1, minutes: 10 * 60 })).toBe(false);
  });
  it('clamps minute arithmetic inside the day', () => {
    expect(addMinutes('09:00', 30)).toBe('09:30');
    expect(addMinutes('23:30', 120)).toBe('23:59');
    expect(addMinutes('00:10', -60)).toBe('00:00');
  });
});

const goodOffer = OfferDraftSchema.parse({ title: 'Fix tap', priceMinor: 30000, serviceLocation: 'at_customer', paymentMethods: ['cash'] });
const ready: ShopDraft = { shopName: 'Somchai', categoryId: 'c1', profilePhotoUri: 'file://p.jpg', location: { lat: 13.75, lng: 100.5 }, offers: [goodOffer], schedule: openDay([], 1) };

describe('publish readiness', () => {
  it('a complete shop has no blockers', () => expect(publishBlockers(ready)).toEqual([]));
  it('lists every missing piece, photo included', () => {
    expect(publishBlockers({ shopName: ' ', categoryId: null, profilePhotoUri: null, offers: [], schedule: [] }))
      .toEqual(['shop_name', 'category', 'profile_photo', 'location', 'offer', 'schedule']);
  });
  it('an uploaded photo counts even when the local file is gone (new phone)', () => {
    expect(publishBlockers({ ...ready, profilePhotoUri: null, profilePhotoPath: 'u/p.jpg' })).toEqual([]);
  });
  it('a shop without a location is blocked: it could never appear on the map', () => {
    expect(publishBlockers({ ...ready, location: null })).toEqual(['location']);
    expect(publishBlockers({ ...ready, location: undefined })).toEqual(['location']);
  });
  it('inactive offers do not count', () => {
    expect(publishBlockers({ ...ready, offers: [{ ...goodOffer, active: false }] })).toEqual(['offer']);
  });
});

describe('going online', () => {
  it('needs approval and readiness', () => {
    expect(canGoOnline('approved', [])).toEqual({ ok: true });
    expect(canGoOnline('pending', [])).toMatchObject({ ok: false, reason: 'Waiting for approval' });
    expect(canGoOnline('draft', [])).toMatchObject({ ok: false });
    expect(canGoOnline('rejected', [])).toMatchObject({ ok: false });
    expect(canGoOnline('approved', ['profile_photo'])).toMatchObject({ ok: false, reason: 'Add a profile photo' });
  });
  it('goes offline after the inactivity limit, and never when the limit is 0', () => {
    expect(shouldGoOffline(0, 29 * 60_000, 30)).toBe(false);
    expect(shouldGoOffline(0, 30 * 60_000, 30)).toBe(true);
    expect(shouldGoOffline(0, 10 ** 9, 0)).toBe(false);
  });
});

describe('offer draft', () => {
  it('rejects empty title, no payment method and negative price', () => {
    const base = { title: 'x', priceMinor: 1, serviceLocation: 'online', paymentMethods: ['cash'] };
    expect(OfferDraftSchema.safeParse(base).success).toBe(true);
    expect(OfferDraftSchema.safeParse({ ...base, title: '  ' }).success).toBe(false);
    expect(OfferDraftSchema.safeParse({ ...base, paymentMethods: [] }).success).toBe(false);
    expect(OfferDraftSchema.safeParse({ ...base, priceMinor: -1 }).success).toBe(false);
    expect(OfferDraftSchema.safeParse({ ...base, serviceLocation: 'moon' }).success).toBe(false);
  });
});
