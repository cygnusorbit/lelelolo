// Lets the Master refund a payment (all of it, or part). The web page sends { "invoice": "in_...", "amount_minor"?: number } with the Master's
// normal sign-in; the answer is { refunded_minor, commissions_voided, commission_already_paid }. Leaving out amount_minor refunds what is left.
// The database says who may do this (billing_refund_info) and records the refund (billing_apply_refund); Stripe's charge.refunded event
// later says the same thing again and changes nothing. A refund never shortens Pro; use "Set Pro dates" for that.
// Secrets: STRIPE_SECRET_KEY (test key unless STRIPE_ALLOW_LIVE=1). SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are provided by Supabase.
import { createClient } from 'npm:@supabase/supabase-js@2';
import { formBody, keyAllowed } from '../_shared/stripe.ts';

import { CORS, preflight } from '../_shared/cors.ts';
const json = (status: number, payload: unknown) => new Response(JSON.stringify(payload), { status, headers: { 'content-type': 'application/json', ...CORS } });

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return preflight();
  if (req.method !== 'POST') return json(405, { error: 'POST only' });
  const key = Deno.env.get('STRIPE_SECRET_KEY');
  if (!keyAllowed(key, Deno.env.get('STRIPE_ALLOW_LIVE') === '1')) return json(500, { error: 'billing is not set up (a Stripe test key is needed)' });
  const db = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
  const jwt = (req.headers.get('authorization') ?? '').replace(/^Bearer\s+/i, '');
  const { data: auth } = await db.auth.getUser(jwt);
  const userId = auth.user?.id;
  if (!userId) return json(401, { error: 'sign in first' });
  const body = (await req.json().catch(() => ({}))) as { invoice?: string; amount_minor?: unknown };
  const invoice = typeof body.invoice === 'string' && /^in_[A-Za-z0-9_]+$/.test(body.invoice) ? body.invoice : null;
  if (!invoice) return json(400, { error: 'an invoice id (in_...) is needed' });

  const { data, error } = await db.rpc('billing_refund_info', { p_user: userId, p_invoice: invoice });
  if (error) return json(500, { error: 'could not read the payment' });
  const info = data as { is_master: boolean; found?: boolean; payment_intent?: string | null; amount_minor?: number; refunded_minor?: number };
  if (!info.is_master) return json(403, { error: 'only the Master can refund' });
  if (!info.found) return json(404, { error: 'that payment is not recorded' });
  if (!info.payment_intent) return json(409, { error: 'this payment has no Stripe payment on record, so it cannot be refunded here' });
  const left = (info.amount_minor ?? 0) - (info.refunded_minor ?? 0);
  if (left <= 0) return json(409, { error: 'this payment is already fully refunded' });
  const amount = body.amount_minor === undefined ? left : body.amount_minor;
  if (typeof amount !== 'number' || !Number.isInteger(amount) || amount <= 0 || amount > left) return json(400, { error: 'the refund must be more than zero and no more than what is left of the payment' });

  const res = await fetch('https://api.stripe.com/v1/refunds', {
    method: 'POST',
    headers: { authorization: `Bearer ${key}`, 'content-type': 'application/x-www-form-urlencoded', 'stripe-version': '2024-06-20', 'idempotency-key': `refund-${invoice}-${info.refunded_minor ?? 0}-${amount}` },
    body: formBody({ payment_intent: info.payment_intent, amount }),
  });
  const refund = (await res.json().catch(() => ({}))) as { id?: string };
  if (!res.ok || !refund.id) return json(502, { error: 'Stripe did not accept the refund' });

  const total = (info.refunded_minor ?? 0) + amount;
  const saved = await db.rpc('billing_apply_refund', { p_event: `refund:${refund.id}`, p_invoice: invoice, p_payment_intent: null, p_total: total, p_by: userId });
  if (saved.error) return json(500, { error: 'Stripe refunded, but the refund could not be recorded; Stripe will tell us shortly' });
  return json(200, saved.data);
});
