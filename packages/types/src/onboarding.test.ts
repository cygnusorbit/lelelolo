import { describe, expect, it } from 'vitest';
import { finishedOnboarding, legalUrl, parseOnboarding } from './onboarding';

describe('onboarding state', () => {
  it('round-trips the saved choices', () => {
    const state = finishedOnboarding(true, new Date('2026-12-12T01:00:00Z'));
    expect(state).toEqual({ done: true, analytics: true, termsAt: '2026-12-12T01:00:00.000Z', synced: false });
    expect(parseOnboarding(JSON.stringify(state))).toEqual(state);
  });
  it('shows the flow again when nothing valid is saved', () => {
    expect(parseOnboarding(null)).toBeNull();
    expect(parseOnboarding('not json')).toBeNull();
    expect(parseOnboarding('{"done":"yes"}')).toBeNull();
  });
  it('builds the terms and privacy addresses', () => {
    expect(legalUrl('https://lelelolo.example/', 'terms')).toBe('https://lelelolo.example/terms');
    expect(legalUrl('https://lelelolo.example', 'privacy')).toBe('https://lelelolo.example/privacy');
    expect(legalUrl('', 'terms')).toBeNull();
    expect(legalUrl(undefined, 'terms')).toBeNull();
    expect(legalUrl('javascript:alert(1)', 'terms')).toBeNull();
  });
});
