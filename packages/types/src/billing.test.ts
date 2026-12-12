import { describe, expect, it } from 'vitest';
import { BillingSettingsSchema, MyBillingSchema, formatPlanPrice, friendlyOrderError, parsePriceInput, priceInputText, toMyBilling } from './index';

describe('billing types', () => {
  it('reads my plan', () => {
    const row = { can_buy: true, pro: false, everyone_pro: false, pro_until: null, price_minor: 29900, currency: 'THB', status: null, cancel_at_period_end: false, has_subscription: false };
    expect(toMyBilling(MyBillingSchema.parse(row))).toEqual({ canBuy: true, pro: false, everyonePro: false, proUntil: null, priceMinor: 29900, currency: 'THB', status: null, cancelAtPeriodEnd: false, hasSubscription: false });
    expect(MyBillingSchema.safeParse({ can_buy: 'yes' }).success).toBe(false);
  });
  it('reads the Master settings', () => {
    expect(BillingSettingsSchema.parse({ billing_on: false, pro_price_minor: null, currency: 'THB', stripe_price_id: null, fee_plan_id: null, everyone_pro: true, active_subscribers: 0 }).active_subscribers).toBe(0);
  });
  it('shows prices', () => {
    expect(formatPlanPrice(29900, 'THB')).toBe('฿299');
    expect(formatPlanPrice(29950, 'THB')).toBe('฿299.50');
    expect(formatPlanPrice(1000, 'USD')).toBe('10.00 USD');
  });
  it('reads the price the Master types', () => {
    expect(parsePriceInput('299')).toBe(29900);
    expect(parsePriceInput(' 299,5 ')).toBe(29950);
    for (const bad of ['', '0', '-5', 'abc', '1.234', '99999999']) expect(parsePriceInput(bad)).toBeNull();
    expect(priceInputText(29900)).toBe('299');
    expect(priceInputText(29950)).toBe('299.50');
    expect(priceInputText(null)).toBe('');
  });
  it('turns billing messages into plain words', () => {
    const generic = friendlyOrderError('something unknown');
    for (const m of ['only the Master can change the billing settings', 'the price must be more than zero', 'billing needs a price and a Stripe price id first', 'turn off "Everyone has Pro" before switching billing on', 'only providers have a plan', 'Pro is not for sale right now', 'you already have Pro; use manage']) {
      expect(friendlyOrderError(m)).not.toBe(generic);
    }
  });
});
