// Stripe calls this when a subscription changes or an invoice is paid or fails. Deploy with --no-verify-jwt (Stripe has no sign-in);
// the Stripe-Signature header is checked instead, against STRIPE_WEBHOOK_SECRET (whsec_..., set with `supabase secrets set`).
// Events used: customer.subscription.created / updated / deleted, invoice.paid, invoice.payment_failed, charge.refunded.
// Any other event is answered "ignored". A failure answers 500 so Stripe sends the event again; each event is handled once (billing_events).
import { createClient } from 'npm:@supabase/supabase-js@2';
import { planStripeEvent, verifyStripeSignature, type StripeEventLike } from '../_shared/stripe.ts';

const json = (status: number, payload: unknown) => new Response(JSON.stringify(payload), { status, headers: { 'content-type': 'application/json' } });

Deno.serve(async (req) => {
  if (req.method !== 'POST') return json(405, { error: 'POST only' });
  const secret = Deno.env.get('STRIPE_WEBHOOK_SECRET');
  const payload = await req.text();
  const valid = secret ? await verifyStripeSignature(payload, req.headers.get('stripe-signature'), secret, Math.floor(Date.now() / 1000)) : false;
  if (!valid) return json(400, { error: 'bad signature' });

  const action = planStripeEvent(JSON.parse(payload) as StripeEventLike);
  if (!action) return json(200, { ignored: true });
  const db = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
  const { data, error } = action.kind === 'subscription'
    ? (action.franchise
      ? await db.rpc('billing_apply_franchise_subscription', { p_event: action.event, p_event_at: action.at, p_sub: action.sub, p_customer: action.customer, p_franchise: action.franchise, p_status: action.status, p_period_end: action.periodEnd, p_cancel: action.cancel })
      : await db.rpc('billing_apply_subscription', { p_event: action.event, p_event_at: action.at, p_sub: action.sub, p_customer: action.customer, p_vendor: action.vendor, p_status: action.status, p_period_end: action.periodEnd, p_cancel: action.cancel }))
    : action.kind === 'invoice'
      ? await db.rpc('billing_apply_invoice', { p_event: action.event, p_invoice: action.invoice, p_customer: action.customer, p_amount_minor: action.amountMinor, p_currency: action.currency, p_paid: action.paid, p_payment_intent: action.paymentIntent })
      : await db.rpc('billing_apply_refund', { p_event: action.event, p_invoice: action.invoice, p_payment_intent: action.paymentIntent, p_total: action.totalMinor });
  if (error) return json(500, { error: 'could not record the event' });
  return json(200, data);
});
