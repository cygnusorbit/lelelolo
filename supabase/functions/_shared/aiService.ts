// The translation service the Master chose on the "Translation service" page (Claude or OpenAI), and one way to ask it. The translate functions use only this file to reach a model.
// The key comes from the database (public.ai_service_for_server, readable by the server only). Without one saved there, the old Supabase secret ANTHROPIC_API_KEY still works for Claude.
// No imports: the tests load this file as it is, and Deno needs the .ts ending that the website's compiler refuses.

export type AiService = { service: 'claude' | 'openai'; model: string; key: string };
export const DEFAULT_CLAUDE_MODEL = 'claude-haiku-5-5';

const isService = (v: unknown): v is AiService['service'] => v === 'claude' || v === 'openai';

/** What the database returned, or null when it is not a usable service. */
export const parseAiService = (v: unknown): AiService | null => {
  const o = v as { service?: unknown; model?: unknown; key?: unknown } | null;
  if (!o || !isService(o.service) || typeof o.model !== 'string' || o.model === '' || typeof o.key !== 'string' || o.key === '') return null;
  return { service: o.service, model: o.model, key: o.key };
};

/** The saved service, else Claude with the old Supabase secret, else null (translation is not set up). */
export const loadAiService = async (db: { rpc: (fn: string) => PromiseLike<{ data: unknown; error: unknown }> }, claudeSecret: string | undefined): Promise<AiService | null> => {
  const { data, error } = await db.rpc('ai_service_for_server');
  const saved = error ? null : parseAiService(data);
  if (saved) return saved;
  return claudeSecret ? { service: 'claude', model: DEFAULT_CLAUDE_MODEL, key: claudeSecret } : null;
};

/** The web request for one question to the service. */
export const requestFor = (ai: AiService, system: string, user: string, maxTokens = 4000): { url: string; headers: Record<string, string>; body: string } =>
  ai.service === 'claude'
    ? { url: 'https://api.anthropic.com/v1/messages', headers: { 'x-api-key': ai.key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json' },
        body: JSON.stringify({ model: ai.model, max_tokens: maxTokens, system, messages: [{ role: 'user', content: user }] }) }
    : { url: 'https://api.openai.com/v1/chat/completions', headers: { authorization: `Bearer ${ai.key}`, 'content-type': 'application/json' },
        body: JSON.stringify({ model: ai.model, max_completion_tokens: maxTokens, messages: [{ role: 'system', content: system }, { role: 'user', content: user }] }) };

/** The answer's text, whichever service gave it ('' when there is none). */
export const answerText = (ai: AiService, payload: unknown): string => {
  if (ai.service === 'claude') {
    const blocks = (payload as { content?: unknown } | null)?.content;
    if (!Array.isArray(blocks)) return '';
    return blocks.map((c) => ((c as { type?: unknown }).type === 'text' && typeof (c as { text?: unknown }).text === 'string' ? (c as { text: string }).text : '')).join('');
  }
  const content = ((payload as { choices?: { message?: { content?: unknown } }[] } | null)?.choices ?? [])[0]?.message?.content;
  return typeof content === 'string' ? content : '';
};

/** Asks the service. ok false means it did not accept the request; text may still be unusable, which the caller checks. */
export const askModel = async (ai: AiService, system: string, user: string, send: typeof fetch = fetch): Promise<{ ok: true; text: string } | { ok: false }> => {
  const r = requestFor(ai, system, user);
  const res = await send(r.url, { method: 'POST', headers: r.headers, body: r.body });
  if (!res.ok) return { ok: false };
  return { ok: true, text: answerText(ai, await res.json().catch(() => null)) };
};
