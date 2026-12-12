'use client';
import { useEffect, useState } from 'react';
import { BillingSettingsSchema, formatPlanPrice, parsePriceInput, priceInputText } from '@lelelolo/types';
import { z } from 'zod';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { Button, Card, Field, H2, Muted, Notice, Row, Select, Switch } from './ui';

const FeePlansSchema = z.array(z.object({ id: z.string(), name: z.string(), model: z.string() }));

/**
 * Stripe Billing for the Pro plan. Test mode first: the secret key and webhook secret live in Supabase secrets, never here. The Master creates the
 * monthly Price in Stripe, pastes its id (price_...), sets the price shown to providers, and switches billing on once "Everyone has Pro" is off.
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
  const [currency, setCurrency] = useState('THB');
  const [priceId, setPriceId] = useState('');
  const [feePlan, setFeePlan] = useState('');
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => {
    const s = settings.data;
    if (!s) return;
    setOn(s.billing_on); setPrice(priceInputText(s.pro_price_minor)); setCurrency(s.currency); setPriceId(s.stripe_price_id ?? ''); setFeePlan(s.fee_plan_id ?? '');
  }, [settings.data]);

  const save = async () => {
    if (!client) return;
    const minor = price.trim() === '' ? null : parsePriceInput(price);
    if (price.trim() !== '' && minor === null) { setProblem('Write the monthly price as a number, for example 299 or 299.50.'); return; }
    setProblem(null);
    await run(async () => client.rpc('set_billing_settings', { p_on: on, p_price_minor: minor, p_currency: currency, p_price_id: priceId.trim() === '' ? null : priceId.trim(), p_fee_plan: feePlan === '' ? null : feePlan }), 'Saved', settings.reload);
  };

  const s = settings.data;
  return (
    <Card>
      <H2>Billing (Stripe, test mode)</H2>
      <Muted>Providers pay for Pro monthly on a Stripe page. While "Everyone has Pro" is on, or billing is off, nothing is sold and nothing is charged. A payment moves the provider's Pro date forward; a later date you set by hand is never shortened.</Muted>
      <Muted>Set up in Stripe (test mode): create a product "Pro" with a monthly Price, paste the Price id below, and send the Stripe events customer.subscription.created, updated, deleted, invoice.paid and invoice.payment_failed to the stripe-webhook function. The Stripe keys are set as Supabase secrets, never on this page (see docs/RELEASE_RUNBOOK.md).</Muted>
      {settings.error ? <Notice kind="error">{settings.error}</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      {s ? <Muted>{s.active_subscribers} paying now{s.pro_price_minor !== null ? ` · price shown to providers: ${formatPlanPrice(s.pro_price_minor, s.currency)} a month` : ''}{s.everyone_pro ? ' · "Everyone has Pro" is still on' : ''}</Muted> : null}
      <Switch label={on ? 'Billing is on' : 'Billing is off'} value={on} disabled={busy} onChange={setOn} />
      <Row>
        <Field label="Monthly price" inputMode="decimal" value={price} onChange={setPrice} placeholder="299" maxLength={10} />
        <Field label="Currency (three letters)" value={currency} onChange={(v) => setCurrency(v.toUpperCase())} maxLength={3} />
      </Row>
      <Row><Field label="Stripe Price id (price_...)" value={priceId} onChange={setPriceId} placeholder="price_..." maxLength={80} /></Row>
      <Select label="Fee plan for affiliate commission (optional)" value={feePlan} onChange={setFeePlan}
        options={[{ value: '', label: 'None (the affiliate\'s own rate)' }, ...(plans.data ?? []).map((p) => ({ value: p.id, label: `${p.name} (${p.model})` }))]} />
      {problem ? <Notice kind="error">{problem}</Notice> : null}
      <Row><Button label="Save billing settings" onClick={() => { void save(); }} disabled={busy} /></Row>
    </Card>
  );
};
