// Sends Expo push notifications to one person. Not called by the apps: a database webhook on push_outbox (insert) calls it
// with the header x-push-secret. It also accepts the plain body below, for tests. SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are provided by Supabase to the function runtime
// (never put in the apps). The shared secret lives in Vault (see supabase/setup/push_webhook.sql) and is read with get_push_secret(); no env secret is needed.
// A sent row is deleted from push_outbox, so the queue cleans itself.
// Body: { "user_id": "<uuid>", "title": "...", "body": "...", "data": { "orderId": "..." } }
// Each phone gets the Thai text when it registered as Thai (and Thai text exists), otherwise the English text.
// A notice (data.noticeId) also goes out in a phone's own language when the Master switched it on and the notice has a translation.
// A message that came from a template (data.messageKey) goes out in the phone's own language when the Master switched that language on and the template has a text for it;
// otherwise the rules above apply, so a phone never gets an empty message.
// or the database webhook shape: { "type": "INSERT", "table": "push_outbox", "record": { "user_id": ..., "title": ..., ... } }
import { createClient } from 'npm:@supabase/supabase-js@2';
import { fillMessage, messageParamsOf } from './message.ts';
import { ringOptions } from './ring.ts';

const EXPO_URL = 'https://exp.host/--/api/v2/push/send';
type Body = { id?: string; user_id?: string; title?: string; body?: string; data?: Record<string, unknown> };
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

  const noticeId = typeof input.data?.noticeId === 'string' ? input.data.noticeId : null;
  const others = [...new Set(devices.map((d) => d.locale).filter((l) => l !== 'en' && l !== 'th'))];
  const noticeTexts = new Map<string, { title?: string; body?: string }>();
  if (noticeId && others.length > 0) {
    const { data: active } = await db.from('languages').select('code').eq('active', true).in('code', others);
    const codes = ((active ?? []) as { code: string }[]).map((l) => l.code);
    const { data: found } = codes.length > 0 ? await db.from('translations').select('language_code, field, text_value').eq('entity', 'notice').eq('entity_id', noticeId).in('language_code', codes) : { data: [] };
    for (const r of (found ?? []) as { language_code: string; field: 'title' | 'body'; text_value: string }[]) noticeTexts.set(r.language_code, { ...noticeTexts.get(r.language_code), [r.field]: r.text_value });
  }

  const messageKey = typeof input.data?.messageKey === 'string' ? input.data.messageKey : null;
  const messageParams = messageParamsOf(input.data);
  const templateTexts = new Map<string, { title: string; body: string }>();
  const offEnglish = [...new Set(devices.map((d) => d.locale).filter((l) => l !== 'en'))];
  if (messageKey && offEnglish.length > 0) {
    const { data: on } = await db.from('languages').select('code').eq('active', true).in('code', offEnglish);
    const codes = ((on ?? []) as { code: string }[]).map((l) => l.code);
    const { data: found } = codes.length > 0 ? await db.from('message_template_texts').select('language_code, title, body').eq('key', messageKey).in('language_code', codes) : { data: [] };
    for (const r of (found ?? []) as { language_code: string; title: string; body: string }[]) templateTexts.set(r.language_code, { title: fillMessage(r.title, messageParams), body: fillMessage(r.body, messageParams) });
  }

  const res = await fetch(EXPO_URL, {
    method: 'POST',
    headers: { 'content-type': 'application/json', accept: 'application/json' },
    body: JSON.stringify(devices.map((d) => {
      const own = noticeTexts.get(d.locale);
      const tpl = templateTexts.get(d.locale);
      return { to: d.token, title: tpl ? tpl.title : own?.title || input.title, body: (tpl ? tpl.body : own?.body || input.body) ?? '', data: input.data ?? {}, sound: 'default', ...ringOptions(input.data) };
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
