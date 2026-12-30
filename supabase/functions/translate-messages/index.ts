// Translates the messages the apps and the server send (the Master's "Message templates" page). Only the Master may call it. Body:
// { "items": [{ "key": "order.accepted", "title": "Order accepted", "body": "..." }], "target": "<a language code the Master switched on, such as th or vi>" } with the Master's normal sign-in;
// the answer is { translations: [{ title, body } | null] } in the same order. A translation that lost or changed a {value} comes back as null.
// It saves nothing: the page saves each text through save_message_text, so a text a person typed is never replaced by a machine one.
// There is no daily limit (only the Master can ask, at most 20 messages a time). The translation service and its key are set on the Master's "Translation service" page (the old Supabase secret ANTHROPIC_API_KEY still works for Claude).
// SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are provided by Supabase.
import { createClient } from 'npm:@supabase/supabase-js@2';
import { parseAppWordingAnswer } from '../_shared/appWording.ts';
import { checkedMessages, flatten, messageSystemPrompt, parseMessageBody } from '../_shared/messageTemplates.ts';
import { askModel, loadAiService } from '../_shared/aiService.ts';

import { CORS, preflight } from '../_shared/cors.ts';
const json = (status: number, payload: unknown) => new Response(JSON.stringify(payload), { status, headers: { 'content-type': 'application/json', ...CORS } });

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return preflight();
  if (req.method !== 'POST') return json(405, { error: 'POST only' });
  const db = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
  const ai = await loadAiService(db, Deno.env.get('ANTHROPIC_API_KEY'));
  if (!ai) return json(503, { error: 'translation is not set up' });
  const jwt = (req.headers.get('authorization') ?? '').replace(/^Bearer\s+/i, '');
  const { data: auth } = await db.auth.getUser(jwt);
  const userId = auth.user?.id;
  if (!userId) return json(401, { error: 'sign in first' });
  const { data: profile } = await db.from('profiles').select('role').eq('id', userId).maybeSingle();
  if ((profile as { role?: string } | null)?.role !== 'master') return json(403, { error: 'only the Master can translate the messages' });
  const parsed = parseMessageBody(await req.json().catch(() => null));
  if (!parsed.ok) return json(400, { error: parsed.error });
  const { items, target } = parsed;
  const { data: lang } = await db.from('languages').select('name_en').eq('code', target).eq('active', true).maybeSingle();
  if (!lang) return json(400, { error: 'unknown or switched-off language' });

  const lines = flatten(items);
  const res = await askModel(ai, messageSystemPrompt((lang as { name_en: string }).name_en), JSON.stringify(lines));
  if (!res.ok) return json(502, { error: 'the translation service did not accept the request' });
  const answer = parseAppWordingAnswer(res.text, lines.length);
  if (!answer) return json(502, { error: 'the translation service gave an answer we could not use' });
  return json(200, { translations: checkedMessages(items, answer) });
});
