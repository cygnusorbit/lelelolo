import { afterEach, describe, expect, it } from 'vitest';
import { endOfLocalDayIso, activeTimeZone, currencyDigits, deviceTimeZone, formatDistance, formatMoney, majorToMinor, minorToMajor, minorToPlain, parseCountrySettings, parseMoney, setCountrySettings } from './index';

const settings = (over: Record<string, string>) => parseCountrySettings({ code: 'XX', currency: 'USD', language: 'en', time_zone: 'America/New_York', phone_code: '+1', date_format: 'mdy', distance_unit: 'mi', ...over });
afterEach(() => setCountrySettings(null));

describe('money in any currency', () => {
  it('knows how many decimals each currency has', () => {
    expect([currencyDigits('THB'), currencyDigits('USD'), currencyDigits('JPY'), currencyDigits('VND'), currencyDigits('KWD')]).toEqual([2, 2, 0, 0, 3]);
  });
  it('shows an amount in its own currency', () => {
    expect(formatMoney(30000, 'THB')).toBe('฿300');
    expect(formatMoney(123450, 'USD')).toBe('$1,234.50');
    expect(formatMoney(500, 'JPY')).toBe('¥500');
    expect(formatMoney(50000, 'VND')).toBe('₫50,000');
    expect(formatMoney(1234, 'KWD').endsWith('1.234')).toBe(true);
    expect(formatMoney(-150, 'THB')).toBe('-฿1.50');
  });
  it('follows the Country when no currency is given, and shows only the number before the settings are known', () => {
    expect(formatMoney(35000)).toBe('350');
    setCountrySettings(settings({}));
    expect(formatMoney(35000)).toBe('$350');
    expect(formatMoney(35000, 'THB')).toBe('฿350');
  });
  it('reads what a person types, with the decimals of that currency', () => {
    expect(parseMoney('1,200.05', 'USD')).toBe(120005);
    expect(parseMoney('$99', 'USD')).toBe(9900);
    expect(parseMoney('500', 'JPY')).toBe(500);
    expect(parseMoney('5.5', 'JPY')).toBeNull();
    expect(parseMoney('1.2345', 'KWD')).toBeNull();
    expect(parseMoney('1.234', 'KWD')).toBe(1234);
    for (const bad of ['', 'abc', '-5', '1.234', '1..2']) expect(parseMoney(bad, 'THB'), bad).toBeNull();
  });
  it('converts for fields and files', () => {
    expect(minorToMajor(35050, 'THB')).toBe('350.50');
    expect(minorToMajor(120000, 'THB')).toBe('1,200');
    expect(minorToPlain(120000, 'JPY')).toBe('120000');
    expect(minorToPlain(120050, 'USD')).toBe('1200.50');
    expect(majorToMinor(300, 'THB')).toBe(30000);
    expect(majorToMinor(300, 'JPY')).toBe(300);
  });
});

describe('the Country settings', () => {
  it('are read from the database row and refused when they are not what it promises', () => {
    expect(settings({})).toEqual({ code: 'XX', currency: 'USD', language: 'en', timeZone: 'America/New_York', phoneCode: '+1', dateFormat: 'mdy', distanceUnit: 'mi' });
    expect(settings({ currency: 'dollars' })).toBeNull();
    expect(settings({ phone_code: '1' })).toBeNull();
    expect(parseCountrySettings(null)).toBeNull();
  });
  it('give the time zone, and the phone own zone until they are known', () => {
    expect(activeTimeZone()).toBe(deviceTimeZone());
    setCountrySettings(settings({ time_zone: 'Asia/Tokyo' }));
    expect(activeTimeZone()).toBe('Asia/Tokyo');
  });
  it('end a day in the zone of the Country', () => {
    expect(endOfLocalDayIso('2026-12-31', 'Asia/Bangkok')).toBe('2026-12-31T23:59:59+07:00');
    expect(endOfLocalDayIso('2026-12-31', 'America/New_York')).toBe('2026-12-31T23:59:59-05:00');
    expect(endOfLocalDayIso('2026-07-01', 'America/New_York')).toBe('2026-07-01T23:59:59-04:00');
    expect(endOfLocalDayIso('2026-12-31', 'Asia/Kolkata')).toBe('2026-12-31T23:59:59+05:30');
    setCountrySettings(settings({ time_zone: 'Asia/Tokyo' }));
    expect(endOfLocalDayIso('2026-12-31')).toBe('2026-12-31T23:59:59+09:00');
  });
  it('switch distances to miles', () => {
    expect(formatDistance(1540)).toBe('1.5 km');
    setCountrySettings(settings({}));
    expect(formatDistance(1609)).toBe('1.0 mi');
    expect(formatDistance(10)).toBe('0.1 mi');
  });
});
