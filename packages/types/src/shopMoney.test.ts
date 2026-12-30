import { afterEach, describe, expect, it } from 'vitest';
import { convertMinor, currencyLabel, currencyName, formatTotals } from './money';
import { setCountrySettings } from './countrySettings';
import { toOrderView, OrderRowSchema, friendlyOrderError } from './orderView';

afterEach(() => setCountrySettings(null));
describe('amounts in more than one currency', () => {
  it('lists each total and never adds them', () => {
    expect(formatTotals([{ currency: 'THB', amount_minor: 120000 }, { currency: 'JPY', amount_minor: 500 }])).toBe('฿1,200 · ¥500');
    expect(formatTotals([], 'USD')).toBe('$0');
  });
  it('converts only with both rates, using the decimals of each currency', () => {
    const rates = new Map([['USD', 1], ['THB', 32], ['JPY', 160]]);
    expect(convertMinor(3200, 'THB', 'JPY', rates)).toBe(160);
    expect(convertMinor(100, 'USD', 'THB', rates)).toBe(3200);
    expect(convertMinor(100, 'EUR', 'THB', rates)).toBeNull();
    expect(convertMinor(100, 'EUR', 'EUR', rates)).toBe(100);
  });
  it('names a currency for a list', () => {
    expect(currencyName('USD')).toBe('USD ($)');
    expect(currencyLabel('JPY')).toBe('JPY');
  });
  it('an order keeps its own currency', () => {
    const row = OrderRowSchema.parse({ id: '00000000-0000-4000-8000-000000000001', vendor_id: '00000000-0000-4000-8000-000000000002', customer_id: '00000000-0000-4000-8000-000000000003', status: 'done', locked_price_minor: 5, currency: 'USD',
      approved_extras_minor: 0, payment_method: 'cash', booked_start: null, booked_end: null, proof_photo_count: 0, created_at: '2026-01-01T00:00:00Z' });
    expect(toOrderView(row).currency).toBe('USD');
  });
  it('the server answers are explained', () => {
    expect(friendlyOrderError('your franchise sets this')).toBe('Your franchise sets this.');
    expect(friendlyOrderError('enter the price in the shop currency')).toBe('Type the price again in your shop currency.');
  });
});
