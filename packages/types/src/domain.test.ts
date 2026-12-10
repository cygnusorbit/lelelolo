import { describe, expect, it } from 'vitest';
import { OfferSchema, roundForPrivacy } from './index';
import { canMarkDone, canTransition, isTerminal, isVendorLocationShareable, orderTotalMinor } from './orders';
import { distanceMeters, visibleCustomerLocation } from './privacy';
import { isAvailableNow, isVisibleOnMap, slotsOverlap } from './availability';
import { RewardRuleSchema, ruleMatches, tokenFiatValueMinor } from './rewards';

const uuid = '123e4567-e89b-12d3-a456-426614174000';

describe('orders', () => {
  it('allows the normal happy path and blocks skipping', () => {
    expect(canTransition('requested', 'accepted')).toBe(true);
    expect(canTransition('accepted', 'on_the_way')).toBe(true);
    expect(canTransition('requested', 'done')).toBe(false);
    expect(canTransition('done', 'cancelled')).toBe(false);
  });
  it('terminal states have no exits', () => {
    expect(isTerminal('done')).toBe(true);
    expect(isTerminal('cancelled')).toBe(true);
    expect(isTerminal('started')).toBe(false);
  });
  it('shares vendor location only while on the way', () => {
    expect(isVendorLocationShareable('on_the_way')).toBe(true);
    for (const s of ['requested', 'accepted', 'arrived', 'started', 'done', 'cancelled'] as const) {
      expect(isVendorLocationShareable(s)).toBe(false);
    }
  });
  it('needs a proof photo to close', () => {
    expect(canMarkDone(0)).toBe(false);
    expect(canMarkDone(1)).toBe(true);
  });
  it('locks price: only approved extras add', () => {
    expect(orderTotalMinor([{ priceMinor: 50000, quantity: 2 }], [10000])).toBe(110000);
    expect(orderTotalMinor([{ priceMinor: 50000, quantity: 2 }])).toBe(100000);
  });
});

describe('privacy', () => {
  const exact = { lat: 13.756331, lng: 100.501762 };
  it('rounds until accepted', () => {
    expect(visibleCustomerLocation(exact, false)).toEqual({ lat: 13.76, lng: 100.5 });
    expect(visibleCustomerLocation(exact, true)).toEqual(exact);
    expect(roundForPrivacy(exact, 1)).toEqual({ lat: 13.8, lng: 100.5 });
  });
  it('computes distance', () => {
    const d = distanceMeters({ lat: 13.75, lng: 100.5 }, { lat: 13.76, lng: 100.5 });
    expect(d).toBeGreaterThan(1100);
    expect(d).toBeLessThan(1120);
  });
});

describe('availability', () => {
  const schedule = [{ weekday: 1, start: '09:00', end: '17:00' }];
  it('requires online and inside schedule', () => {
    expect(isAvailableNow(true, schedule, { weekday: 1, minutes: 9 * 60 })).toBe(true);
    expect(isAvailableNow(true, schedule, { weekday: 1, minutes: 17 * 60 })).toBe(false);
    expect(isAvailableNow(true, schedule, { weekday: 2, minutes: 10 * 60 })).toBe(false);
    expect(isAvailableNow(false, schedule, { weekday: 1, minutes: 10 * 60 })).toBe(false);
  });
  it('hides offline or unpublished vendors', () => {
    expect(isVisibleOnMap(false, true)).toBe(false);
    expect(isVisibleOnMap(true, false)).toBe(false);
    expect(isVisibleOnMap(true, true)).toBe(true);
  });
  it('detects overlapping slots', () => {
    expect(slotsOverlap({ start: 60, end: 120 }, { start: 90, end: 150 })).toBe(true);
    expect(slotsOverlap({ start: 60, end: 120 }, { start: 120, end: 150 })).toBe(false);
  });
});

describe('rewards', () => {
  const rule = RewardRuleSchema.parse({ id: 'r1', action: 'order_completed', audience: 'customer', coins: 50, oncePerUser: false, dailyCap: 2, minOrderValueMinor: 10000 });
  const ev = { action: 'order_completed', audience: 'customer' as const, orderValueMinor: 20000, at: '2026-12-10T00:00:00Z' };
  it('matches when conditions hold', () => {
    expect(ruleMatches(rule, ev, { grantedForRuleCount: 0, grantedTodayForRule: 0 })).toBe(true);
  });
  it('respects min value, daily cap and inactive flag', () => {
    expect(ruleMatches(rule, { ...ev, orderValueMinor: 5000 }, { grantedForRuleCount: 0, grantedTodayForRule: 0 })).toBe(false);
    expect(ruleMatches(rule, ev, { grantedForRuleCount: 5, grantedTodayForRule: 2 })).toBe(false);
    expect(ruleMatches({ ...rule, active: false }, ev, { grantedForRuleCount: 0, grantedTodayForRule: 0 })).toBe(false);
  });
  it('once-per-user blocks repeats', () => {
    expect(ruleMatches({ ...rule, oncePerUser: true }, ev, { grantedForRuleCount: 1, grantedTodayForRule: 0 })).toBe(false);
  });
  it('values tokens at the stored rate (100 coins = 1 THB = 100 satang)', () => {
    expect(tokenFiatValueMinor(250, 100)).toBe(250);
  });
});

describe('OfferSchema', () => {
  it('rejects bad data and accepts good data', () => {
    const good = { id: uuid, franchiseId: uuid, vendorId: uuid, categoryId: uuid, type: 'service', title: 'Fix tap', priceMinor: 30000, currency: 'THB', serviceLocation: 'at_customer', paymentMethods: ['cash'] };
    expect(OfferSchema.safeParse(good).success).toBe(true);
    expect(OfferSchema.safeParse({ ...good, paymentMethods: [] }).success).toBe(false);
    expect(OfferSchema.safeParse({ ...good, priceMinor: -1 }).success).toBe(false);
    expect(OfferSchema.safeParse({ ...good, type: 'weapon' }).success).toBe(false);
  });
});
