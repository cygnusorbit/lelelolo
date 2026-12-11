// Sends Expo push notifications to one person. Not called by the apps: a database webhook on push_outbox (insert) calls it
// with the header x-push-secret. It also accepts the plain body below, for tests. SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are provided by Supabase to the function runtime
// (never put in the apps). The shared secret lives in Vault (see supabase/setup/push_webhook.sql) and is read with get_push_secret(); no env secret is needed.
// A sent row is deleted from push_outbox, so the queue cleans itself.
// Body: { "user_id": "<uuid>", "title": "...", "body": "...", "title_th": "...", "body_th": "...", "data": { "orderId": "..." } }
// Each phone gets the Thai text when it registered as Thai (and Thai text exists), otherwise the English text.
// or the database webhook shape: { "type": "INSERT", "table": "push_outbox", "record": { "user_id": ..., "title": ..., ... } }
import { createClient } from 'npm:@supabase/supabase-js@2';
import { ringOptions } from './ring.ts';

const EXPO_URL = 'https://exp.host/--/api/v2/push/send';
type Body = { id?: string; user_id?: string; title?: string; body?: string; title_th?: string | null; body_th?: string | null; data?: Record<string, unknown> };
const json = (status: number, payload: unknown) => new Response(JSON.stringify(payload), { status, headers: { 'content-type': 'application/json' } });

// Removes a queued notification once it has been handed to the push service.
const dropQueued = async (db: ReturnType<typeof createClient>, id?: string) => { if (id) await db.from('push_outbox').delete().eq('id', id); };

Deno.serve(async (req) => {
  const db = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
  const { data: secret } = await db.rpc('get_push_secret');
  if (!secret || req.headers.get('x-push-secret') !== secret) return json(401, { error: 'not allowed' });
  if (req.method !== 'POST') return json(405, { error: 'POST only' });
  const raw = (await req.json().catch(() => ({}))) as Body & { record?: Body };
  const input: Body = raw.record ?? raw;
  if (!input.user_id || !input.title) return json(400, { error: 'user_id and title are required' });

  const { data: rows, error } = await db.from('device_push_tokens').select('token, locale').eq('user_id', input.user_id);
  if (error) return json(500, { error: 'could not read tokens' });
  const devices = (rows ?? []) as { token: string; locale: string }[];
  const tokens = devices.map((d) => d.token);
  if (tokens.length === 0) { await dropQueued(db, input.id); return json(200, { sent: 0 }); }

  const res = await fetch(EXPO_URL, {
    method: 'POST',
    headers: { 'content-type': 'application/json', accept: 'application/json' },
    body: JSON.stringify(devices.map((d) => {
      const thai = d.locale === 'th' && !!input.title_th;
      return { to: d.token, title: thai ? input.title_th : input.title, body: (thai ? input.body_th : input.body) ?? '', data: input.data ?? {}, sound: 'default', ...ringOptions(input.data) };
    })),
  });
  if (!res.ok) return json(502, { error: 'push service refused the request' });
  const { data: tickets } = (await res.json()) as { data?: { status: string; details?: { error?: string } }[] };
  // Phones that uninstalled the app: remove their tokens so we stop sending to them.
  await dropQueued(db, input.id);
  const dead = tokens.filter((_t: string, i: number) => tickets?.[i]?.details?.error === 'DeviceNotRegistered');
  if (dead.length > 0) await db.from('device_push_tokens').delete().in('token', dead);
  return json(200, { sent: tokens.length - dead.length, removed: dead.length });
});
