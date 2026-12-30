// Lets the Master set a plan's monthly price from the website. Body: { "plan": "pro" | "standard" | "white_label", "amount_minor": 900 } with the Master's
// normal sign-in; the answer is { plan, price_minor, price_id, currency }. Stripe prices cannot be edited, so this makes a NEW monthly Price (in the
// billing settings currency, on the same Stripe product as the plan's current Price, or on a new product when the plan has none yet) and saves its id.
// People already subscribed keep the price they signed up at. The database checks for the Master (billing_price_info) and saves the result (billing_apply_price).
// Secrets: STRIPE_SECRET_KEY (test key unless STRIPE_ALLOW_LIVE=1). SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are provided by Supabase.
import { createClient } from 'npm:@supabase/supabase-js@2';
import { PRICE_PLANS, formBody, keyAllowed, newPriceBody, newProductBody, priceAmountOk, type PricePlan } from '../_shared/stripe.ts';

const STRIPE = 'https://api.stripe.com/v1';
import { CORS, preflight } from '../_shared/cors.ts';
const json = (status: number, payload: unknown) => new Response(JSON.stringify(payload), { status, headers: { 'content-type': 'application/json', ...CORS } });

const stripe = async (key: string, method: 'GET' | 'POST', path: string, body?: Record<string, unknown>): Promise<{ ok: boolean; data: Record<string, unknown> }> => {
  const res = await fetch(`${STRIPE}${path}`, {
    method,
    headers: { authorization: `Bearer ${key}`, 'stripe-version': '2024-06-20', ...(body ? { 'content-type': 'application/x-www-form-urlencoded' } : {}) },
    body: body ? formBody(body) : undefined,
  });
  return { ok: res.ok, data: (await res.json().catch(() => ({}))) as Record<string, unknown> };
};
const stripeMessage = (data: Record<string, unknown>): string => {
  const message = (data['error'] as { message?: unknown } | undefined)?.message;
  return typeof message === 'string' ? `Stripe said: ${message}` : 'Stripe did not accept the request';
};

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
  const body = (await req.json().catch(() => ({}))) as { plan?: string; amount_minor?: unknown };
  const plan = PRICE_PLANS.find((p) => p === body.plan) as PricePlan | undefined;
  if (!plan) return json(400, { error: 'plan must be pro, standard or white_label' });
  if (!priceAmountOk(body.amount_minor)) return json(400, { error: 'the price must be a whole number of cents or satang, more than zero' });

  const { data, error } = await db.rpc('billing_price_info', { p_user: userId, p_plan: plan });
  if (error) return json(500, { error: 'could not read the billing settings' });
  const info = data as { is_master: boolean; currency?: string; price_id?: string | null };
  if (!info.is_master) return json(403, { error: 'only the Master can set prices' });

  let product: string | null = null;
  if (info.price_id) {
    const current = await stripe(key!, 'GET', `/prices/${encodeURIComponent(info.price_id)}`);
    if (current.ok && typeof current.data['product'] === 'string') product = current.data['product'];
  }
  if (!product) {
    const made = await stripe(key!, 'POST', '/products', newProductBody(plan));
    if (!made.ok || typeof made.data['id'] !== 'string') return json(502, { error: stripeMessage(made.data) });
    product = made.data['id'];
  }
  const price = await stripe(key!, 'POST', '/prices', newPriceBody(product, info.currency ?? 'USD', body.amount_minor, plan));
  if (!price.ok || typeof price.data['id'] !== 'string') return json(502, { error: stripeMessage(price.data) });

  const saved = await db.rpc('billing_apply_price', { p_user: userId, p_plan: plan, p_amount: body.amount_minor, p_price_id: price.data['id'] });
  if (saved.error) return json(500, { error: `Stripe made the price (${price.data['id']}) but it could not be saved; paste that id into the settings by hand` });
  return json(200, saved.data);
});
