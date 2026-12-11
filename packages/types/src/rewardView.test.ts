import { describe, expect, it } from 'vitest';
import { emptyHandymanDraft, handymanProblem, inviteKind, levelFraction, normaliseInviteCode, rewardReasonKey, toProgress, toRewardView } from './index';

describe('rewards helpers', () => {
  it('shows how far through a level someone is', () => {
    expect(levelFraction({ xp: 0, level: 1, xpForNextLevel: 100 })).toBe(0);
    expect(levelFraction({ xp: 50, level: 1, xpForNextLevel: 100 })).toBe(0.5);
    expect(levelFraction({ xp: 250, level: 2, xpForNextLevel: 400 })).toBe(0.5);
  });
  it('reads the progress row', () => {
    expect(toProgress({ coins: 5, pending_coins: 2, xp: 10, level: 1, xp_for_next_level: 100 })).toEqual({ coins: 5, pendingCoins: 2, xp: 10, level: 1, xpForNextLevel: 100, coinsValueMinor: null, badges: [] });
    expect(toProgress({ coins: 250, pending_coins: 0, xp: 0, level: 1, xp_for_next_level: 100, coins_value_minor: 250, currency: 'THB', badges: [{ code: 'regular', name_en: 'Regular', name_th: 'ขาประจำ', icon: 'star', awarded_at: '2026-12-11T00:00:00Z' }] }))
      .toMatchObject({ coinsValueMinor: 250, badges: [{ code: 'regular', nameTh: 'ขาประจำ', icon: 'star' }] });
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
