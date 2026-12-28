import { describe, expect, it } from 'vitest';
import { badgeName, tierText, emptyHandymanDraft, handymanProblem, inviteKind, levelFraction, normaliseInviteCode, rewardReasonKey, toProgress, toRewardView } from './index';

describe('rewards helpers', () => {
  it('shows how far through a level someone is', () => {
    expect(levelFraction({ xp: 0, level: 1, xpForNextLevel: 100 })).toBe(0);
    expect(levelFraction({ xp: 50, level: 1, xpForNextLevel: 100 })).toBe(0.5);
    expect(levelFraction({ xp: 250, level: 2, xpForNextLevel: 400 })).toBe(0.5);
  });
  it('reads the progress row', () => {
    expect(toProgress({ coins: 5, pending_coins: 2, xp: 10, level: 1, xp_for_next_level: 100 })).toEqual({ coins: 5, pendingCoins: 2, xp: 10, level: 1, xpForNextLevel: 100, coinsValueMinor: null, badges: [] });
    expect(toProgress({ coins: 250, pending_coins: 0, xp: 0, level: 1, xp_for_next_level: 100, coins_value_minor: 250, currency: 'THB', badges: [{ code: 'regular', name_en: 'Regular', icon: 'star', awarded_at: '2026-12-11T00:00:00Z' }] }))
      .toMatchObject({ coinsValueMinor: 250, badges: [{ code: 'regular', nameEn: 'Regular', icon: 'star' }] });
  });
  it('names the reason, with a neutral line for the unknown', () => {
    expect(rewardReasonKey('order_done')).toBe('rewards.reason.order_done');
    expect(rewardReasonKey('seed')).toBe('rewards.reason.other');
  });
  it('turns a ledger row into a view', () => {
    expect(toRewardView({ id: '123e4567-e89b-12d3-a456-426614174001', amount: 5, xp: 1, reason: 'reward:review_written', status: 'pending', release_at: '2026-12-20T00:00:00Z', created_at: '2026-12-11T00:00:00Z' }))
      .toMatchObject({ action: 'review_written', status: 'pending', seen: true, releaseAtMs: Date.parse('2026-12-20T00:00:00Z') });
  });
  it('tells vendor and handyman codes apart, ignoring case and spaces', () => {
    expect(inviteKind(' v1a2b3c4 ')).toBe('vendor');
    expect(inviteKind('H0000000')).toBe('handyman');
    expect(inviteKind('X1234567')).toBeNull();
    expect(inviteKind('V123')).toBeNull();
    expect(normaliseInviteCode(' ab ')).toBe('AB');
  });
  it('checks the handyman invite form', () => {
    expect(handymanProblem(emptyHandymanDraft)).toBe('rewards.err.name');
    expect(handymanProblem({ name: 'A', phone: 'abc', service: 'x' })).toBe('rewards.err.phone');
    expect(handymanProblem({ name: 'A', phone: '081 234 5678', service: ' ' })).toBe('rewards.err.service');
    expect(handymanProblem({ name: 'A', phone: '081 234 5678', service: 'Plumber' })).toBeNull();
  });
});

describe('tier texts', () => {
  const tier = { from_level: 5, name_en: 'Silver', benefits_en: 'Perks' };
  it('uses English from the tier itself, in any language that has no translation', () => {
    expect(tierText(tier, 'en')).toEqual({ name: 'Silver', benefits: 'Perks' });
    expect(tierText(tier, 'th')).toEqual({ name: 'Silver', benefits: 'Perks' });
  });
  it('shows the Thai translation like any other language', () => {
    expect(tierText({ ...tier, other: { name: 'ซิลเวอร์', benefits: 'สิทธิ' } }, 'th')).toEqual({ name: 'ซิลเวอร์', benefits: 'สิทธิ' });
  });
  it('prefers the translated text of another language, field by field, and ignores a blank one', () => {
    expect(tierText({ ...tier, other: { name: 'Bạc' } }, 'en')).toEqual({ name: 'Bạc', benefits: 'Perks' });
    expect(tierText({ ...tier, other: { name: ' ', benefits: 'Ưu đãi' } }, 'en')).toEqual({ name: 'Silver', benefits: 'Ưu đãi' });
  });
});

describe('badge names', () => {
  const b = { code: 'regular', nameEn: 'Regular', icon: 'ribbon', awardedAtMs: 0 };
  it('uses English from the badge itself when no name was written for the language', () => {
    expect(badgeName(b)).toBe('Regular');
  });
  it('shows the Thai name like any other language', () => {
    expect(badgeName({ ...b, other: 'ขาประจำ' })).toBe('ขาประจำ');
  });
  it('prefers the name written for another language and ignores a blank one', () => {
    expect(badgeName({ ...b, other: 'Khách quen' })).toBe('Khách quen');
    expect(badgeName({ ...b, other: '  ' })).toBe('Regular');
  });
});
