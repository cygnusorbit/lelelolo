// Small, pure helpers for the Stripe Edge Functions (no network, no Deno APIs), so they can be tested in Node. Web Crypto only.

const encoder = new TextEncoder();
const hex = (buf: ArrayBuffer): string => Array.from(new Uint8Array(buf), (b) => b.toString(16).padStart(2, '0')).join('');

/** Same result whatever the position of the first difference, so the time taken does not leak the signature. */
const sameText = (a: string, b: string): boolean => {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i += 1) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
};

/** The signature Stripe puts in the Stripe-Signature header: HMAC-SHA256 of "<timestamp>.<raw body>" with the webhook secret. */
export const signStripePayload = async (payload: string, timestamp: number, secret: string): Promise<string> => {
  const key = await crypto.subtle.importKey('raw', encoder.encode(secret), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return hex(await crypto.subtle.sign('HMAC', key, encoder.encode(`${timestamp}.${payload}`)));
};

/** True only for an untouched body, signed with our secret, no older than the tolerance (default 5 minutes). The raw text must be used, not parsed JSON. */
export const verifyStripeSignature = async (payload: string, header: string | null, secret: string, nowSeconds: number, toleranceSeconds = 300): Promise<boolean> => {
  if (!header || !secret) return false;
  const parts = header.split(',').map((p) => p.trim().split('=') as [string, string]);
  const timestamp = Number(parts.find(([k]) => k === 't')?.[1]);
  const candidates = parts.filter(([k]) => k === 'v1').map(([, v]) => v ?? '');
  if (!Number.isFinite(timestamp) || candidates.length === 0) return false;
  if (Math.abs(nowSeconds - timestamp) > toleranceSeconds) return false;
  const expected = await signStripePayload(payload, timestamp, secret);
  return candidates.some((c) => sameText(c, expected));
};

/** Stripe wants form encoding with brackets: { a: { b: 1 }, c: ['x'] } becomes a[b]=1&c[0]=x. Undefined and null are left out. */
export const formBody = (input: Record<string, unknown>): string => {
  const pairs: string[] = [];
  const walk = (prefix: string, value: unknown): void => {
    if (value === undefined || value === null) return;
    if (Array.isArray(value)) value.forEach((v, i) => walk(`${prefix}[${i}]`, v));
    else if (typeof value === 'object') Object.entries(value as Record<string, unknown>).forEach(([k, v]) => walk(`${prefix}[${k}]`, v));
    else pairs.push(`${encodeURIComponent(prefix)}=${encodeURIComponent(String(value))}`);
  };
  Object.entries(input).forEach(([k, v]) => walk(k, v));
  return pairs.join('&');
};

/** A test key (sk_test_) is always fine. A live key (sk_live_) only when billing was deliberately allowed to go live. */
export const keyAllowed = (key: string | undefined, allowLive: boolean): boolean =>
  !!key && (key.startsWith('sk_test_') || key.startsWith('rk_test_') || (allowLive && (key.startsWith('sk_live_') || key.startsWith('rk_live_'))));

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
export type StripeEventLike = { id?: string; type?: string; created?: number; data?: { object?: Record<string, unknown> } };
export type BillingAction =
  | { kind: 'subscription'; event: string; at: string; sub: string; customer: string | null; vendor: string | null; status: string; periodEnd: string | null; cancel: boolean }
  | { kind: 'invoice'; event: string; invoice: string; customer: string; amountMinor: number; currency: string; paid: boolean };

const isoFromSeconds = (s: unknown): string | null => (typeof s === 'number' && Number.isFinite(s) ? new Date(s * 1000).toISOString() : null);
const text = (v: unknown): string | null => (typeof v === 'string' && v !== '' ? v : null);

/** What our database should do for a Stripe event, or null for an event we do not use. */
export const planStripeEvent = (event: StripeEventLike): BillingAction | null => {
  const obj = event.data?.object;
  const id = text(event.id);
  if (!obj || !id) return null;
  if (event.type === 'customer.subscription.created' || event.type === 'customer.subscription.updated' || event.type === 'customer.subscription.deleted') {
    const sub = text(obj['id']);
    const at = isoFromSeconds(event.created);
    if (!sub || !at) return null;
    const items = (obj['items'] as { data?: { current_period_end?: number }[] } | undefined)?.data;
    const metadata = (obj['metadata'] ?? {}) as Record<string, unknown>;
    const vendor = text(metadata['vendor_id']);
    return {
      kind: 'subscription', event: id, at, sub, customer: text(obj['customer']), vendor: vendor && UUID.test(vendor) ? vendor : null,
      status: event.type === 'customer.subscription.deleted' ? 'canceled' : (text(obj['status']) ?? 'incomplete'),
      // Newer Stripe API versions keep the period on the item, older ones on the subscription.
      periodEnd: isoFromSeconds(obj['current_period_end']) ?? isoFromSeconds(items?.[0]?.current_period_end), cancel: obj['cancel_at_period_end'] === true,
    };
  }
  if (event.type === 'invoice.paid' || event.type === 'invoice.payment_failed') {
    const invoice = text(obj['id']);
    const customer = text(obj['customer']);
    const paid = event.type === 'invoice.paid';
    const amount = paid ? obj['amount_paid'] : obj['amount_due'];
    if (!invoice || !customer || typeof amount !== 'number' || !Number.isInteger(amount) || amount < 0) return null;
    return { kind: 'invoice', event: id, invoice, customer, amountMinor: amount, currency: text(obj['currency']) ?? '', paid };
  }
  return null;
};
