import { describe, expect, it } from 'vitest';
import { emptyVoucherDraft, humaniseAction, isVoucherCode, normaliseVoucherCode, toClaimView, voucherProblem, wholeNumber } from './vouchers';

const claim = (status: 'active' | 'redeemed', expires: string) => ({ id: '00000000-0000-0000-0000-000000000001', code: 'ABCDEF0123', status, coin_price: 10, expires_at: expires, redeemed_at: status === 'redeemed' ? expires : null, vouchers: { title: 'Free check' } });

describe('vouchers', () => {
  it('whole numbers only', () => {
    expect(wholeNumber(' 40 ')).toBe(40);
    expect(wholeNumber('4.5')).toBeNull();
    expect(wholeNumber('-3')).toBeNull();
    expect(wholeNumber('')).toBeNull();
  });
  it('a voucher form is checked field by field', () => {
    const ok = { ...emptyVoucherDraft, title: 'Free check', coinPrice: '40' };
    expect(voucherProblem(ok)).toBeNull();
    expect(voucherProblem({ ...ok, title: ' ' })).toBe('voucher.err.title');
    expect(voucherProblem({ ...ok, coinPrice: '0' })).toBe('voucher.err.price');
    expect(voucherProblem({ ...ok, stock: 'x' })).toBe('voucher.err.stock');
    expect(voucherProblem({ ...ok, stock: '' })).toBeNull();
    expect(voucherProblem({ ...ok, validDays: '400' })).toBe('voucher.err.days');
  });
  it('an unused claim past its end shows as expired; a used one stays used', () => {
    const now = Date.parse('2026-12-16T00:00:00Z');
    expect(toClaimView(claim('active', '2026-12-15T00:00:00Z'), now).status).toBe('expired');
    expect(toClaimView(claim('active', '2026-12-20T00:00:00Z'), now).status).toBe('active');
    expect(toClaimView(claim('redeemed', '2026-12-15T00:00:00Z'), now).status).toBe('redeemed');
  });
  it('only a 10 character code is a voucher code, in any letter case', () => {
    expect(isVoucherCode(' abcdef0123 ')).toBe(true);
    expect(normaliseVoucherCode(' abcdef0123 ')).toBe('ABCDEF0123');
    expect(isVoucherCode('lelelolo://shop/xyz')).toBe(false);
    expect(isVoucherCode('ABCDEF012')).toBe(false);
  });
  it('an action code without a translation reads as words', () => {
    expect(humaniseAction('order_done')).toBe('Order done');
  });
});
