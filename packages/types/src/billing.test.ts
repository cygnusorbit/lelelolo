import { describe, expect, it } from 'vitest';
import { UnpaidFranchisesSchema, describeUnpaidStage, unpaidRuleValid } from './billing';
import { BillingReportSchema, BillingSettingsSchema, MyBillingSchema, MyFranchiseBillingSchema, refundableMinor, formatPlanPrice, friendlyOrderError, parsePriceInput, priceInputText, toMyBilling } from './index';

describe('billing types', () => {
  it('reads my plan', () => {
    const row = { can_buy: true, pro: false, everyone_pro: false, pro_until: null, price_minor: 29900, currency: 'THB', status: null, cancel_at_period_end: false, has_subscription: false };
    expect(toMyBilling(MyBillingSchema.parse(row))).toEqual({ canBuy: true, pro: false, everyonePro: false, proUntil: null, priceMinor: 29900, currency: 'THB', status: null, cancelAtPeriodEnd: false, hasSubscription: false });
    expect(MyBillingSchema.safeParse({ can_buy: 'yes' }).success).toBe(false);
  });
  it('reads the Master settings', () => {
    expect(BillingSettingsSchema.parse({ billing_on: false, pro_price_minor: null, currency: 'THB', stripe_price_id: null, fee_plan_id: null, everyone_pro: true, active_subscribers: 0, std_price_minor: null, std_price_id: null, wl_price_minor: null, wl_price_id: null, franchise_subscribers: 0 }).active_subscribers).toBe(0);
  });
  it('shows prices', () => {
    expect(formatPlanPrice(29900, 'THB')).toBe('฿299');
    expect(formatPlanPrice(29950, 'THB')).toBe('฿299.50');
    expect(formatPlanPrice(1000, 'USD')).toBe('$10');
    expect(formatPlanPrice(1050, 'USD')).toBe('$10.50');
    expect(formatPlanPrice(5000, 'JPY')).toBe('¥5,000');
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

describe('franchise billing and the report', () => {
  it('reads a franchise plan and refuses an unknown plan name', () => {
    const ok = { plan: 'white_label', franchise: 'Sukhumvit', can_buy: true, price_minor: 149900, currency: 'THB', status: null, cancel_at_period_end: false, paid_until: null, has_subscription: false };
    expect(MyFranchiseBillingSchema.parse(ok).plan).toBe('white_label');
    expect(MyFranchiseBillingSchema.safeParse({ ...ok, plan: 'gold' }).success).toBe(false);
  });
  it('reads the report and works out what can still be refunded', () => {
    const report = { currency: 'THB', billing_on: true, mrr_minor: 79800, provider_subscribers: 1, standard_franchises: 1, white_label_franchises: 0, cancelling: 0, pro_by_hand: 2,
      everyone_pro: false, revenue_30d_minor: 100, refunded_30d_minor: 0, failures: [{ invoice: 'in_1', kind: 'provider', who: 'Shop', amount_minor: 29900, currency: 'THB', attempts: 2, last_failed_at: '2026-12-01T00:00:00Z' }],
      invoices: [{ invoice: 'in_2', kind: 'franchise', who: null, amount_minor: 49900, currency: 'THB', refunded_minor: 9900, paid_at: '2026-12-01T00:00:00Z' }] };
    expect(BillingReportSchema.parse(report).invoices[0]!.who).toBeNull();
    expect(refundableMinor({ amount_minor: 49900, refunded_minor: 9900 })).toBe(40000);
    expect(refundableMinor({ amount_minor: 100, refunded_minor: 100 })).toBe(0);
  });
  it('explains the new database messages in plain words', () => {
    expect(friendlyOrderError('only the Master can see the billing report')).not.toContain('Master can see');
    expect(friendlyOrderError('only franchise staff have a franchise plan')).not.toContain('franchise staff have');
  });
});

describe('unpaid franchises', () => {
  const base = { limit_days: 14, block_days: 30 };
  it('says nothing at stage 0 and something plain at every other stage, never threatening customers or orders', () => {
    expect(describeUnpaidStage({ unpaid_stage: 0, ...base })).toBeNull();
    expect(describeUnpaidStage({ unpaid_stage: 1, ...base })).toMatch(/did not go through/);
    expect(describeUnpaidStage({ unpaid_stage: 2, ...base })).toMatch(/After 14 days/);
    expect(describeUnpaidStage({ unpaid_stage: 3, ...base })).toMatch(/After 30 days/);
    expect(describeUnpaidStage({ unpaid_stage: 4, ...base })).toMatch(/approving new vendors/i);
    for (const stage of [3, 4]) expect(describeUnpaidStage({ unpaid_stage: stage, ...base })).toMatch(/not affected/);
  });
  it('old answers without the overdue fields read as nothing wrong', () => {
    const m = MyFranchiseBillingSchema.parse({ plan: 'standard', franchise: 'A', can_buy: false, price_minor: null, currency: 'THB', status: null, cancel_at_period_end: false, paid_until: null, has_subscription: false });
    expect(m).toMatchObject({ unpaid_stage: 0, unpaid_days: null, warn_days: 7, limit_days: 14, block_days: 30 });
  });
  it('checks the day counts the Master types', () => {
    expect(unpaidRuleValid(7, 14, 30)).toBe(true);
    for (const bad of [[14, 7, 30], [7, 14, 14], [0, 14, 30], [7, 14, 400], [7.5, 14, 30]] as const) expect(unpaidRuleValid(bad[0], bad[1], bad[2])).toBe(false);
  });
  it('reads the Master list', () => {
    const list = { enabled: true, warn_days: 7, limit_days: 14, block_days: 30, rows: [{ franchise_id: 'f', name: 'A', plan: 'white_label', days: 15, stage: 3, amount_minor: 149900, currency: 'thb', attempts: 2, excused: false, note: null }] };
    expect(UnpaidFranchisesSchema.parse(list).rows[0]?.stage).toBe(3);
    expect(UnpaidFranchisesSchema.safeParse({ ...list, rows: [{ ...list.rows[0], stage: 9 }] }).success).toBe(false);
  });
});
