import { describe, expect, it } from 'vitest';
import { requestStatusText } from './request';

const NOW = 1_000_000;
describe('requestStatusText', () => {
  it('says Looking nearby while an open request has time left', () => expect(requestStatusText({ status: 'open', expiresAtMs: NOW + 1 }, NOW)).toBe('Looking nearby'));
  it('says Expired when an open request ran out of time', () => {
    expect(requestStatusText({ status: 'open', expiresAtMs: NOW }, NOW)).toBe('Expired');
    expect(requestStatusText({ status: 'open', expiresAtMs: NOW - 1 }, NOW)).toBe('Expired');
  });
  it('shows chosen and cancelled whatever the clock says', () => {
    expect(requestStatusText({ status: 'matched', expiresAtMs: NOW - 5 }, NOW)).toBe('Provider chosen');
    expect(requestStatusText({ status: 'cancelled', expiresAtMs: NOW + 5 }, NOW)).toBe('Cancelled');
  });
});
