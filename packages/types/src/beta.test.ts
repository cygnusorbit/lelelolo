import { describe, expect, it } from 'vitest';
import { BetaInfoSchema, BetaProgressSchema, friendlyOrderError, noBeta, progressText, targetReached, toBetaInfo } from './index';

describe('beta types', () => {
  it('reads the public beta answer', () => {
    expect(toBetaInfo(BetaInfoSchema.parse({ open: true, ends_on: '2027-03-31', reward: '3 months of Pro' }))).toEqual({ open: true, endsOn: '2027-03-31', reward: '3 months of Pro' });
    expect(BetaInfoSchema.safeParse({ open: 'yes' }).success).toBe(false);
  });
  it('shows no beta until the answer arrives', () => {
    expect(noBeta.open).toBe(false);
  });
  it('writes progress against a target, or the plain number when there is none', () => {
    expect(progressText(12, 20)).toBe('12 of 20');
    expect(progressText(12, null)).toBe('12');
    expect(targetReached(20, 20)).toBe(true);
    expect(targetReached(19, 20)).toBe(false);
    expect(targetReached(500, null)).toBe(false);
  });
  it('reads the Master numbers', () => {
    const row = { beta_open: true, open_now: true, ends_on: null, founding_reward: '', targets: { vendors: null, jobs: 100, repeat: null }, vendors: 3, jobs: 4, repeat_customers: 1, founding_vendors: 3 };
    expect(BetaProgressSchema.parse(row).targets.jobs).toBe(100);
  });
  it('turns the database messages into plain keys', () => {
    const generic = friendlyOrderError('something unknown');
    expect(friendlyOrderError('only the Master can change the beta settings')).toBe('Only the Master can do this.');
    expect(friendlyOrderError('only the Master can see the beta numbers')).toBe('Only the Master can do this.');
    expect(friendlyOrderError('targets cannot be negative')).not.toBe(generic);
    expect(friendlyOrderError('the reward text is too long (300 characters at most)')).not.toBe(generic);
  });
});
