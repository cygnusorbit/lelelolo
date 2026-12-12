import { describe, expect, it } from 'vitest';
import { formBody, keyAllowed, planStripeEvent, signStripePayload, verifyStripeSignature } from '../../../supabase/functions/_shared/stripe';

const SECRET = 'whsec_test';
const NOW = 1_800_000_000;
const VENDOR = '123e4567-e89b-12d3-a456-426614174001';

describe('stripe signature', () => {
  it('accepts a body signed with our secret', async () => {
    const sig = await signStripePayload('{"a":1}', NOW, SECRET);
    expect(await verifyStripeSignature('{"a":1}', `t=${NOW},v1=${sig}`, SECRET, NOW + 10)).toBe(true);
  });
  it('accepts when one of several v1 signatures matches', async () => {
    const sig = await signStripePayload('x', NOW, SECRET);
    expect(await verifyStripeSignature('x', `t=${NOW},v1=deadbeef,v1=${sig}`, SECRET, NOW)).toBe(true);
  });
  it('refuses a changed body, a wrong secret, an old timestamp, and a missing or odd header', async () => {
    const sig = await signStripePayload('x', NOW, SECRET);
    expect(await verifyStripeSignature('y', `t=${NOW},v1=${sig}`, SECRET, NOW)).toBe(false);
    expect(await verifyStripeSignature('x', `t=${NOW},v1=${sig}`, 'whsec_other', NOW)).toBe(false);
    expect(await verifyStripeSignature('x', `t=${NOW},v1=${sig}`, SECRET, NOW + 301)).toBe(false);
    expect(await verifyStripeSignature('x', null, SECRET, NOW)).toBe(false);
    expect(await verifyStripeSignature('x', 'garbage', SECRET, NOW)).toBe(false);
    expect(await verifyStripeSignature('x', `t=${NOW},v1=${sig}`, '', NOW)).toBe(false);
  });
});

describe('form body', () => {
  it('nests with brackets and skips empty values', () => {
    expect(decodeURIComponent(formBody({ mode: 'subscription', line_items: [{ price: 'price_1', quantity: 1 }], subscription_data: { metadata: { vendor_id: 'v' } }, skip: undefined, none: null })))
      .toBe('mode=subscription&line_items[0][price]=price_1&line_items[0][quantity]=1&subscription_data[metadata][vendor_id]=v');
  });
});

describe('which keys are allowed', () => {
  it('allows test keys always and live keys only when allowed', () => {
    expect(keyAllowed('sk_test_abc', false)).toBe(true);
    expect(keyAllowed('sk_live_abc', false)).toBe(false);
    expect(keyAllowed('sk_live_abc', true)).toBe(true);
    expect(keyAllowed(undefined, true)).toBe(false);
    expect(keyAllowed('pk_test_abc', true)).toBe(false);
  });
});

describe('planning an event', () => {
  const subEvent = (type: string, obj: Record<string, unknown>) => ({ id: 'evt_1', type, created: 1_800_000_000, data: { object: { id: 'sub_1', customer: 'cus_1', status: 'active', metadata: { vendor_id: VENDOR }, ...obj } } });
  it('reads a subscription with the period on the subscription', () => {
    expect(planStripeEvent(subEvent('customer.subscription.updated', { current_period_end: 1_802_592_000, cancel_at_period_end: true }))).toEqual({
      kind: 'subscription', event: 'evt_1', at: new Date(1_800_000_000_000).toISOString(), sub: 'sub_1', customer: 'cus_1', vendor: VENDOR, status: 'active',
      periodEnd: new Date(1_802_592_000_000).toISOString(), cancel: true });
  });
  it('reads the period from the item in newer API versions', () => {
    const a = planStripeEvent(subEvent('customer.subscription.created', { items: { data: [{ current_period_end: 1_802_592_000 }] } }));
    expect(a).toMatchObject({ kind: 'subscription', periodEnd: new Date(1_802_592_000_000).toISOString(), cancel: false });
  });
  it('treats a deleted subscription as cancelled and ignores a vendor id that is not a uuid', () => {
    expect(planStripeEvent(subEvent('customer.subscription.deleted', { status: 'active', metadata: { vendor_id: 'nope' } }))).toMatchObject({ status: 'canceled', vendor: null });
  });
  it('reads paid and failed invoices', () => {
    const inv = (type: string, obj: Record<string, unknown>) => ({ id: 'evt_2', type, data: { object: { id: 'in_1', customer: 'cus_1', currency: 'thb', ...obj } } });
    expect(planStripeEvent(inv('invoice.paid', { amount_paid: 29900, amount_due: 0 }))).toEqual({ kind: 'invoice', event: 'evt_2', invoice: 'in_1', customer: 'cus_1', amountMinor: 29900, currency: 'thb', paid: true });
    expect(planStripeEvent(inv('invoice.payment_failed', { amount_paid: 0, amount_due: 29900 }))).toMatchObject({ paid: false, amountMinor: 29900 });
  });
  it('ignores other events and broken ones', () => {
    expect(planStripeEvent({ id: 'e', type: 'charge.succeeded', data: { object: { id: 'ch_1' } } })).toBeNull();
    expect(planStripeEvent({ id: 'e', type: 'invoice.paid', data: { object: { id: 'in_1', customer: 'cus_1', amount_paid: 'lots' } } })).toBeNull();
    expect(planStripeEvent({ type: 'invoice.paid' })).toBeNull();
    expect(planStripeEvent({ id: 'e', type: 'customer.subscription.updated', data: { object: { id: 'sub_1' } } })).toBeNull();
  });
});
