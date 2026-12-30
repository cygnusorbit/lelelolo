// Opens a Stripe page for the signed-in vendor: Checkout to start the Pro subscription, or the Customer Portal to change the card or cancel.
// Franchise staff send "target": "franchise" to do the same for their franchise plan (Standard or White-label, chosen by the franchise's plan).
// The app sends { "mode": "checkout" | "portal", "target"?: "franchise" } with the person's normal sign-in; the answer is { "url": "https://..." } to open in the browser.
// Secrets (set with `supabase secrets set`, never in the apps): STRIPE_SECRET_KEY (a test key, sk_test_...), BILLING_RETURN_URL (a web page, https://...).
// STRIPE_ALLOW_LIVE=1 is needed before a live key is accepted. SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are provided by Supabase.
import { createClient } from 'npm:@supabase/supabase-js@2';
import { formBody, keyAllowed } from '../_shared/stripe.ts';

const STRIPE = 'https://api.stripe.com/v1';
import { CORS, preflight } from '../_shared/cors.ts';
const json = (status: number, payload: unknown) => new Response(JSON.stringify(payload), { status, headers: { 'content-type': 'application/json', ...CORS } });

const stripePost = async (key: string, path: string, body: Record<string, unknown>): Promise<{ ok: boolean; data: Record<string, unknown> }> => {
  const res = await fetch(`${STRIPE}${path}`, {
    method: 'POST',
    headers: { authorization: `Bearer ${key}`, 'content-type': 'application/x-www-form-urlencoded', 'stripe-version': '2024-06-20' },
    body: formBody(body),
  });
  return { ok: res.ok, data: (await res.json().catch(() => ({}))) as Record<string, unknown> };
};

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return preflight();
  if (req.method !== 'POST') return json(405, { error: 'POST only' });
  const key = Deno.env.get('STRIPE_SECRET_KEY');
  const returnUrl = Deno.env.get('BILLING_RETURN_URL');
  if (!keyAllowed(key, Deno.env.get('STRIPE_ALLOW_LIVE') === '1')) return json(500, { error: 'billing is not set up (a Stripe test key is needed)' });
  if (!returnUrl || !/^https:\/\//.test(returnUrl)) return json(500, { error: 'billing is not set up (a return page is needed)' });

  const db = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
  const jwt = (req.headers.get('authorization') ?? '').replace(/^Bearer\s+/i, '');
  const { data: auth } = await db.auth.getUser(jwt);
  const userId = auth.user?.id;
  if (!userId) return json(401, { error: 'sign in first' });
  const { mode, target } = (await req.json().catch(() => ({}))) as { mode?: string; target?: string };
  if (mode !== 'checkout' && mode !== 'portal') return json(400, { error: 'mode must be checkout or portal' });
  const franchise = target === 'franchise';

  // Who is buying: a vendor (Pro) or a member of franchise staff (the franchise plan). Each has its own price, customer and metadata.
  const { data: info, error } = franchise
    ? await db.rpc('billing_franchise_checkout_info', { p_user: userId })
    : await db.rpc('billing_checkout_info', { p_vendor: userId });
  if (error) return json(500, { error: 'could not read the plan' });
  if (!info) return json(403, { error: franchise ? 'only franchise staff have a franchise plan' : 'only providers have a plan' });
  const state = info as { can_buy: boolean; price_id: string | null; customer_id: string | null; has_subscription: boolean; franchise_id?: string };
  const owner = franchise ? { key: 'franchise_id', id: state.franchise_id ?? '' } : { key: 'vendor_id', id: userId };
  if (!owner.id) return json(500, { error: 'could not read the plan' });

  let customer = state.customer_id;
  if (!customer) {
    if (mode === 'portal') return json(409, { error: 'there is no subscription to manage yet' });
    if (!state.can_buy) return json(409, { error: franchise ? 'the franchise plan is not for sale right now' : 'Pro is not for sale right now' });
    const made = await stripePost(key!, '/customers', { metadata: { [owner.key]: owner.id } });
    customer = typeof made.data['id'] === 'string' ? made.data['id'] : null;
    if (!made.ok || !customer) return json(502, { error: 'Stripe did not accept the request' });
    const saved = franchise
      ? await db.rpc('billing_set_franchise_customer', { p_franchise: owner.id, p_customer: customer })
      : await db.rpc('billing_set_customer', { p_vendor: userId, p_customer: customer });
    if (saved.error) return json(500, { error: 'could not save the customer' });
  }

  if (mode === 'portal') {
    const session = await stripePost(key!, '/billing_portal/sessions', { customer, return_url: returnUrl });
    return typeof session.data['url'] === 'string' && session.ok ? json(200, { url: session.data['url'] }) : json(502, { error: 'Stripe did not accept the request' });
  }
  if (!state.can_buy || !state.price_id) return json(409, { error: franchise ? 'the franchise plan is not for sale right now' : 'Pro is not for sale right now' });
  if (state.has_subscription) return json(409, { error: franchise ? 'you already have a franchise plan; use manage' : 'you already have Pro; use manage' });
  const session = await stripePost(key!, '/checkout/sessions', {
    mode: 'subscription', customer, client_reference_id: userId,
    line_items: [{ price: state.price_id, quantity: 1 }],
    subscription_data: { metadata: { [owner.key]: owner.id } },
    success_url: returnUrl, cancel_url: returnUrl,
  });
  return typeof session.data['url'] === 'string' && session.ok ? json(200, { url: session.data['url'] }) : json(502, { error: 'Stripe did not accept the request' });
});
