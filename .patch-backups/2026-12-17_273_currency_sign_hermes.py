"""Patch 273: the app crashed on Home ("Intl.NumberFormat(...).formatToParts is not a function") because the phone's JavaScript engine (Hermes) has no NumberFormat.formatToParts.
Root cause: currencySymbol() in packages/types/src/money.ts. It now reads the sign from format(0) (which every engine has) by dropping the digits and spaces; the code is used when nothing is left.
Sweep: the only other formatToParts is Intl.DateTimeFormat in booking.ts, which Hermes does support; the other Intl uses are resolvedOptions() and toLocaleDateString(), also supported."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("273_currency_sign_hermes")
M = "packages/types/src/money.ts"
p.replace_once(M, """    const part = new Intl.NumberFormat('en', { style: 'currency', currency, currencyDisplay: 'narrowSymbol' }).formatToParts(0).find((x) => x.type === 'currency');
    if (part) symbol = part.value;""", """    // format(0) exists on every phone; NumberFormat.formatToParts does not (Hermes). Drop the digits, separators and spaces and what is left is the sign.
    const sign = new Intl.NumberFormat('en', { style: 'currency', currency, currencyDisplay: 'narrowSymbol' }).format(0).replace(/[\\d\\s.,\\u00a0\\u202f]/g, '');
    if (sign !== '') symbol = sign;""")
p.create("packages/types/src/moneyNoParts.test.ts", r"""import { afterEach, describe, expect, it } from 'vitest';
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
""")
p.apply()
