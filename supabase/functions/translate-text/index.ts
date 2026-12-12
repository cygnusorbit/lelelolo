// Translates the text providers typed (shop names, service titles) into the app language. Body: { "texts": ["..."], "target": "en" | "th" } with the person's normal
// sign-in; the answer is { translations: ["..."] } in the same order. Each text is translated once and kept in text_translations (by hash), so the cost stays small.
// A person can ask for at most TRANSLATE_LIMITS.dailyTexts new texts a day (translate_usage).
// Secrets: ANTHROPIC_API_KEY (set it as a Supabase secret, never in a chat or in the app). Without it the function answers 503 and the apps show the original text.
// SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are provided by Supabase.
import { createClient } from 'npm:@supabase/supabase-js@2';
import { TRANSLATE_LIMITS, modelText, parseModelTranslations, parseTranslateBody, sha256Hex, translationSystemPrompt } from '../_shared/translate.ts';

const MODEL = 'claude-haiku-5-5';
const json = (status: number, payload: unknown) => new Response(JSON.stringify(payload), { status, headers: { 'content-type': 'application/json' } });
const bangkokDay = (): string => new Date(Date.now() + 7 * 3600_000).toISOString().slice(0, 10);

Deno.serve(async (req) => {
  if (req.method !== 'POST') return json(405, { error: 'POST only' });
  const apiKey = Deno.env.get('ANTHROPIC_API_KEY');
  if (!apiKey) return json(503, { error: 'translation is not set up' });
  const db = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
  const jwt = (req.headers.get('authorization') ?? '').replace(/^Bearer\s+/i, '');
  const { data: auth } = await db.auth.getUser(jwt);
  const userId = auth.user?.id;
  if (!userId) return json(401, { error: 'sign in first' });
  const parsed = parseTranslateBody(await req.json().catch(() => null));
  if (!parsed.ok) return json(400, { error: parsed.error });
  const { texts, target } = parsed;

  const hashes = await Promise.all(texts.map(sha256Hex));
  const { data: cached, error: cacheError } = await db.from('text_translations').select('source_hash, translated').eq('target_lang', target).in('source_hash', hashes);
  if (cacheError) return json(500, { error: 'could not read the saved translations' });
  const known = new Map((cached ?? []).map((r: { source_hash: string; translated: string }) => [r.source_hash, r.translated]));
  const missing = [...new Set(hashes.filter((h) => !known.has(h)))];

  if (missing.length > 0) {
    const day = bangkokDay();
    const { data: usage } = await db.from('translate_usage').select('texts').eq('user_id', userId).eq('day', day).maybeSingle();
    const used = (usage as { texts: number } | null)?.texts ?? 0;
    if (used + missing.length > TRANSLATE_LIMITS.dailyTexts) return json(429, { error: 'daily translation limit reached' });

    const toAsk = missing.map((h) => texts[hashes.indexOf(h)]!);
    const res = await fetch('https://api.anthropic.com/v1/messages', {
      method: 'POST',
      headers: { 'x-api-key': apiKey, 'anthropic-version': '2023-06-01', 'content-type': 'application/json' },
      body: JSON.stringify({ model: MODEL, max_tokens: 4000, system: translationSystemPrompt(target), messages: [{ role: 'user', content: JSON.stringify(toAsk) }] }),
    });
    if (!res.ok) return json(502, { error: 'the translation service did not accept the request' });
    const answer = parseModelTranslations(modelText(await res.json().catch(() => null)), toAsk.length);
    if (!answer) return json(502, { error: 'the translation service gave an answer we could not use' });

    const rows = missing.map((h, i) => ({ source_hash: h, target_lang: target, translated: answer[i]! }));
    const saved = await db.from('text_translations').upsert(rows, { onConflict: 'source_hash,target_lang' });
    if (saved.error) return json(500, { error: 'could not save the translations' });
    await db.from('translate_usage').upsert({ user_id: userId, day, texts: used + missing.length }, { onConflict: 'user_id,day' });
    rows.forEach((r) => known.set(r.source_hash, r.translated));
  }
  return json(200, { translations: hashes.map((h) => known.get(h) ?? null) });
});
