import { describe, expect, it } from 'vitest';
import { bpsToPercent, canOpen, homeFor, percentToBps, toE164 } from './access';

describe('access', () => {
  it('master opens everything, franchise staff only the franchise area, nobody else anything', () => {
    expect(canOpen('master', 'master')).toBe(true);
    expect(canOpen('master', 'franchise')).toBe(true);
    expect(canOpen('franchise', 'franchise')).toBe(true);
    expect(canOpen('franchise', 'master')).toBe(false);
    for (const r of ['vendor', 'customer', 'driver', 'affiliate', null] as const) { expect(canOpen(r, 'master')).toBe(false); expect(canOpen(r, 'franchise')).toBe(false); }
  });
  it('sends people to the right home', () => {
    expect(homeFor('master')).toBe('/admin');
    expect(homeFor('franchise')).toBe('/franchise');
    expect(homeFor('customer')).toBeNull();
    expect(homeFor(null)).toBeNull();
  });
  it('reads Thai phone numbers', () => {
    expect(toE164('081 234 5678')).toBe('+66812345678');
    expect(toE164('+66812345678')).toBe('+66812345678');
    expect(toE164('(081) 234-5678')).toBe('+66812345678');
    expect(toE164('12')).toBeNull();
    expect(toE164('abc')).toBeNull();
  });
  it('converts commission percentages', () => {
    expect(percentToBps('7.5')).toBe(750);
    expect(percentToBps('7,5')).toBe(750);
    expect(percentToBps('20')).toBe(2000);
    expect(percentToBps('20.1')).toBeNull();
    expect(percentToBps('-1')).toBeNull();
    expect(percentToBps('')).toBeNull();
    expect(percentToBps('abc')).toBeNull();
    expect(bpsToPercent(1000)).toBe('10%');
    expect(bpsToPercent(750)).toBe('7.50%');
  });
});
