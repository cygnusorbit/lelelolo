import { afterEach, describe, expect, it } from 'vitest';
import { currencySymbol, formatMoney } from './money';

type Proto = { formatToParts?: unknown };
const proto = Intl.NumberFormat.prototype as unknown as Proto;
const original = proto.formatToParts;
afterEach(() => { proto.formatToParts = original; });

describe('currency sign on a phone without NumberFormat.formatToParts (Hermes)', () => {
  it('still finds the sign, and formats prices, without calling formatToParts', () => {
    proto.formatToParts = undefined;
    expect(currencySymbol('PHP')).toBe('₱'); // a currency no other test has cached
    expect(currencySymbol('PLN')).toBe('zł');
    expect(formatMoney(35000, 'PHP')).toBe('₱350');
  });
});
