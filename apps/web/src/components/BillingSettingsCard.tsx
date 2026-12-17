'use client';
import { useEffect, useState } from 'react';
import { BillingSettingsSchema, formatPlanPrice, parsePriceInput, priceInputText } from '@lelelolo/types';
import { z } from 'zod';
import { getClient } from '../lib/supabase';
import { callBillingFunction } from '../lib/billingCall';
import { useAction, useLoad } from '../lib/useLoad';
import { Button, Card, Field, H2, Muted, Notice, Row, Select, Switch } from './ui';

const FeePlansSchema = z.array(z.object({ id: z.string(), name: z.string(), model: z.string() }));

/**
 * Stripe Billing for the Pro plan. Test mode first: the secret key and webhook secret live in Supabase secrets, never here. The Master creates the
 * monthly Price in Stripe, pastes its id (price_...), sets the price shown to vendors, and switches billing on once "Everyone has Pro" is off.
 */
export const BillingSettingsCard = () => {
  const client = getClient();
  const settings = useLoad(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    const { data, error } = await client.rpc('get_billing_settings');
    if (error) return { data: null, error };
    const parsed = BillingSettingsSchema.safeParse(data);
    return parsed.success ? { data: parsed.data, error: null } : { data: null, error: { message: 'The billing settings could not be read.' } };
  });
  const plans = useLoad(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    const { data, error } = await client.from('fee_plans').select('id, name, model').order('name');
    if (error) return { data: null, error };
    const parsed = FeePlansSchema.safeParse(data);
    return parsed.success ? { data: parsed.data, error: null } : { data: null, error: { message: 'The fee plans could not be read.' } };
  });
  const { busy, message, run } = useAction();
  const [on, setOn] = useState(false);
  const [price, setPrice] = useState('');
  const [currency, setCurrency] = useState('');
  const [priceId, setPriceId] = useState('');
  const [feePlan, setFeePlan] = useState('');
  const [stdPrice, setStdPrice] = useState('');
  const [stdId, setStdId] = useState('');
  const [wlPrice, setWlPrice] = useState('');
  const [wlId, setWlId] = useState('');
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => {
    const s = settings.data;
    if (!s) return;
    setOn(s.billing_on); setPrice(priceInputText(s.pro_price_minor)); setCurrency(s.currency); setPriceId(s.stripe_price_id ?? ''); setFeePlan(s.fee_plan_id ?? '');
    setStdPrice(priceInputText(s.std_price_minor)); setStdId(s.std_price_id ?? ''); setWlPrice(priceInputText(s.wl_price_minor)); setWlId(s.wl_price_id ?? '');
  }, [settings.data]);

  const save = async () => {
    if (!client) return;
    const minor = price.trim() === '' ? null : parsePriceInput(price);
    if (price.trim() !== '' && minor === null) { setProblem('Write the monthly price as a number, for example 299 or 299.50.'); return; }
    setProblem(null);
    await run(async () => client.rpc('set_billing_settings', { p_on: on, p_price_minor: minor, p_currency: currency, p_price_id: priceId.trim() === '' ? null : priceId.trim(), p_fee_plan: feePlan === '' ? null : feePlan }), 'Saved', settings.reload);
  };

  /** Stripe prices cannot be edited, so "Set price" makes a new monthly Price in Stripe for the typed amount and saves its id. Current subscribers keep their old price. */
  const createStripePrice = async (plan: 'pro' | 'standard' | 'white_label', typed: string) => {
    if (!client) return;
    const minor = parsePriceInput(typed);
    if (minor === null) { setProblem('Write the monthly price as a number first, for example 9 or 9.50.'); return; }
    setProblem(null);
    await run(async () => {
      const answer = await callBillingFunction(client, 'billing-set-price', { plan, amount_minor: minor });
      return { error: answer.error ? { message: answer.error } : null };
    }, 'New price created in Stripe and saved. People already subscribed keep their old price.', settings.reload);
  };

  const saveFranchise = async () => {
    if (!client) return;
    const std = stdPrice.trim() === '' ? null : parsePriceInput(stdPrice);
    const wl = wlPrice.trim() === '' ? null : parsePriceInput(wlPrice);
    if ((stdPrice.trim() !== '' && std === null) || (wlPrice.trim() !== '' && wl === null)) { setProblem('Write each monthly price as a number, for example 499 or 1499.50.'); return; }
    setProblem(null);
    await run(async () => client.rpc('set_franchise_prices', { p_std_minor: std, p_std_id: stdId.trim() === '' ? null : stdId.trim(), p_wl_minor: wl, p_wl_id: wlId.trim() === '' ? null : wlId.trim() }), 'Saved', settings.reload);
  };

  const s = settings.data;
  return (
    <Card title="Billing (Stripe, test mode)">
      <Muted>Vendors pay for Pro monthly on a Stripe page. While "Everyone has Pro" is on, or billing is off, nothing is sold and nothing is charged. A payment moves the vendor's Pro date forward; a later date you set by hand is never shortened.</Muted>
      <Muted>Set up in Stripe (test mode): create a product "Pro" with a monthly Price, paste the Price id below, and send the Stripe events customer.subscription.created, updated, deleted, invoice.paid, invoice.payment_failed and charge.refunded to the stripe-webhook function. The Stripe keys are set as Supabase secrets, never on this page (see docs/RELEASE_RUNBOOK.md).</Muted>
      {settings.error ? <Notice kind="error">{settings.error}</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      {s ? <Muted>{s.active_subscribers} paying now{s.pro_price_minor !== null ? ` · price shown to vendors: ${formatPlanPrice(s.pro_price_minor, s.currency)} a month` : ''}{s.everyone_pro ? ' · "Everyone has Pro" is still on' : ''}</Muted> : null}
      <Switch label={on ? 'Billing is on' : 'Billing is off'} value={on} disabled={busy} onChange={setOn} />
      <Row>
        <Field kind="money" currency={currency} label="Monthly price" inputMode="decimal" value={price} onChange={setPrice} placeholder="299" maxLength={10} />
        <Field label="Currency (three letters)" value={currency} onChange={(v) => setCurrency(v.toUpperCase())} maxLength={3} />
      </Row>
      <Row><Field label="Stripe Price id (price_...)" value={priceId} onChange={setPriceId} placeholder="price_..." maxLength={80} /></Row>
      <Row><Button label="Set Pro price in Stripe" variant="secondary" disabled={busy} onClick={() => { void createStripePrice('pro', price); }} /></Row>
      <Muted>Set price makes a new monthly Price in Stripe in the currency above (save the currency first) and fills in its id. It needs the Stripe key to be set.</Muted>
      <Select label="Fee plan for affiliate commission (optional)" value={feePlan} onChange={setFeePlan}
        options={[{ value: '', label: 'None (the affiliate\'s own rate)' }, ...(plans.data ?? []).map((p) => ({ value: p.id, label: `${p.name} (${p.model})` }))]} />
      {problem ? <Notice kind="error">{problem}</Notice> : null}
      <Row><Button label="Save billing settings" onClick={() => { void save(); }} disabled={busy} /></Row>
      <H2>Franchise plans</H2>
      <Muted>Each franchise pays monthly for its own plan (Standard or White-label) on Stripe's page, in the same currency and under the same on/off switch as Pro. Paying only records the paid-until date: it never locks a franchise or changes its plan. {s ? `${s.franchise_subscribers} paying now.` : ''}</Muted>
      <Row>
        <Field kind="money" currency={currency} label="Standard monthly price" inputMode="decimal" value={stdPrice} onChange={setStdPrice} placeholder="499" maxLength={10} />
        <Field label="Standard Stripe Price id" value={stdId} onChange={setStdId} placeholder="price_..." maxLength={80} />
      </Row>
      <Row>
        <Field kind="money" currency={currency} label="White-label monthly price" inputMode="decimal" value={wlPrice} onChange={setWlPrice} placeholder="1499" maxLength={10} />
        <Field label="White-label Stripe Price id" value={wlId} onChange={setWlId} placeholder="price_..." maxLength={80} />
      </Row>
      <Row>
        <Button label="Set Standard price in Stripe" variant="secondary" disabled={busy} onClick={() => { void createStripePrice('standard', stdPrice); }} />
        <Button label="Set White-label price in Stripe" variant="secondary" disabled={busy} onClick={() => { void createStripePrice('white_label', wlPrice); }} />
      </Row>
      <Row><Button label="Save franchise prices" onClick={() => { void saveFranchise(); }} disabled={busy} /></Row>
    </Card>
  );
};
