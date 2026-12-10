import { describe, expect, it } from 'vitest';
import { distanceMeters } from './privacy';
import { etaMinutes, formatAge, formatDistance, locationFreshness } from './tracking';
import { AnswerSchema, NewRequestSchema, createRequestRpcArgs, formatCountdown, isRequestOpen, requestRadiusMeters, requestSecondsLeft, toOfferView } from './request';
import { friendlyOrderError, toMessageView } from './orderView';

const bkk = { lat: 13.7563, lng: 100.5018 };
describe('tracking', () => {
  it('measures distance on the ground', () => {
    expect(distanceMeters(bkk, bkk)).toBe(0);
    const d = distanceMeters(bkk, { lat: 13.7563, lng: 100.5118 }); // 0.01 degrees of longitude at this latitude
    expect(d).toBeGreaterThan(1050); expect(d).toBeLessThan(1100);
    expect(distanceMeters(bkk, { lat: 14.7563, lng: 100.5018 })).toBeCloseTo(111_195, -2);
  });
  it('estimates arrival at city speed, never below 1 minute', () => {
    expect(etaMinutes(0)).toBe(1);
    expect(etaMinutes(416)).toBe(1);
    expect(etaMinutes(5000)).toBe(12);
    expect(etaMinutes(5000, 50)).toBe(6);
  });
  it('words for distance and age', () => {
    expect(formatDistance(3)).toBe('10 m');
    expect(formatDistance(432)).toBe('430 m');
    expect(formatDistance(1540)).toBe('1.5 km');
    expect(formatAge(1000, 4000)).toBe('3 s ago');
    expect(formatAge(0, 125_000)).toBe('2 min ago');
    expect(formatAge(5000, 1000)).toBe('0 s ago');
  });
  it('a location older than a minute is stale', () => {
    expect(locationFreshness(0, 60_000)).toBe('live');
    expect(locationFreshness(0, 60_001)).toBe('stale');
  });
});

describe('request now rules', () => {
  const t0 = 1_000_000;
  it('the search widens 3 km, 5 km, 10 km (same steps as the database)', () => {
    expect(requestRadiusMeters(t0, t0)).toBe(3000);
    expect(requestRadiusMeters(t0, t0 + 119_999)).toBe(3000);
    expect(requestRadiusMeters(t0, t0 + 120_000)).toBe(5000);
    expect(requestRadiusMeters(t0, t0 + 240_000)).toBe(10_000);
  });
  it('countdown and open state', () => {
    expect(requestSecondsLeft(t0 + 61_500, t0)).toBe(62);
    expect(requestSecondsLeft(t0, t0 + 5)).toBe(0);
    expect(formatCountdown(62)).toBe('1:02');
    expect(isRequestOpen({ status: 'open', expiresAtMs: t0 + 1 }, t0)).toBe(true);
    expect(isRequestOpen({ status: 'open', expiresAtMs: t0 }, t0)).toBe(false);
    expect(isRequestOpen({ status: 'matched', expiresAtMs: t0 + 99 }, t0)).toBe(false);
  });
  const good = { categoryId: '00000000-0000-4000-8000-000000000101', note: '  leaking tap ', budgetMinor: 50000, paymentMethod: 'cash', location: { lat: 13.75, lng: 100.5 } };
  it('a request needs a service and a location; the note is trimmed and capped', () => {
    const p = NewRequestSchema.parse(good);
    expect(p.note).toBe('leaking tap');
    expect(createRequestRpcArgs(p)).toEqual({ p_category: good.categoryId, p_note: 'leaking tap', p_budget_minor: 50000, p_payment: 'cash', p_lat: 13.75, p_lng: 100.5 });
    expect(NewRequestSchema.safeParse({ ...good, location: undefined }).success).toBe(false);
    expect(NewRequestSchema.safeParse({ ...good, categoryId: 'cat-plumbing' }).success).toBe(false);
    expect(NewRequestSchema.safeParse({ ...good, note: 'x'.repeat(501) }).success).toBe(false);
    expect(NewRequestSchema.safeParse({ ...good, location: { lat: 99, lng: 0 } }).success).toBe(false);
    expect(NewRequestSchema.safeParse({ ...good, budgetMinor: -1 }).success).toBe(false);
  });
  it('an answer needs a price and an arrival time from 1 to 600 minutes', () => {
    expect(AnswerSchema.safeParse({ priceMinor: 45000, etaMinutes: 20 }).success).toBe(true);
    for (const bad of [{ priceMinor: -1, etaMinutes: 20 }, { priceMinor: 1.5, etaMinutes: 20 }, { priceMinor: 100, etaMinutes: 0 }, { priceMinor: 100, etaMinutes: 601 }]) {
      expect(AnswerSchema.safeParse(bad).success).toBe(false);
    }
  });
  it('an offer without a shop name still has a readable name', () => {
    const v = toOfferView({ id: '123e4567-e89b-12d3-a456-426614174001', vendor_id: '123e4567-e89b-12d3-a456-426614174002', shop_name: ' ', price_minor: 1, eta_minutes: 5, distance_m: null, created_at: '' });
    expect(v.shopName).toBe('Provider');
  });
});

describe('wording and chat photos', () => {
  it('request and photo errors are shown in plain words', () => {
    expect(friendlyOrderError('this request is no longer open')).toBe('This request is no longer open');
    expect(friendlyOrderError('too many open requests')).toMatch(/3 open requests/);
    expect(friendlyOrderError('photos can be added once you have arrived, until the job is done')).toMatch(/once you have arrived/);
    expect(friendlyOrderError('proof photos are counted from uploads')).toBe('Something went wrong. Please try again');
  });
  it('a message row may carry a photo path', () => {
    const base = { id: '123e4567-e89b-12d3-a456-426614174001', conversation_id: '123e4567-e89b-12d3-a456-426614174002', sender_id: '123e4567-e89b-12d3-a456-426614174003', body: '', created_at: '2026-12-10T10:00:00Z' };
    expect(toMessageView({ ...base, image_path: 'c/a.jpg' }).imagePath).toBe('c/a.jpg');
    expect(toMessageView(base).imagePath).toBeNull();
  });
});
