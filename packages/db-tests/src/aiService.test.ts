import { describe, expect, it } from 'vitest';
import { answerText, askModel, loadAiService, parseAiService, requestFor, type AiService } from '../../../supabase/functions/_shared/aiService';

const claude: AiService = { service: 'claude', model: 'claude-haiku-5-5', key: 'k-claude' };
const openai: AiService = { service: 'openai', model: 'gpt-4o-mini', key: 'k-openai' };
const dbWith = (data: unknown, error: unknown = null) => ({ rpc: async (fn: string) => { expect(fn).toBe('ai_service_for_server'); return { data, error }; } });

describe('translation service helper', () => {
  it('builds the right request for each service', () => {
    const c = requestFor(claude, 'SYS', 'USER');
    expect(c.url).toBe('https://api.anthropic.com/v1/messages');
    expect(c.headers['x-api-key']).toBe('k-claude');
    expect(JSON.parse(c.body)).toEqual({ model: 'claude-haiku-5-5', max_tokens: 4000, system: 'SYS', messages: [{ role: 'user', content: 'USER' }] });
    const o = requestFor(openai, 'SYS', 'USER');
    expect(o.url).toBe('https://api.openai.com/v1/chat/completions');
    expect(o.headers.authorization).toBe('Bearer k-openai');
    expect(JSON.parse(o.body)).toEqual({ model: 'gpt-4o-mini', max_completion_tokens: 4000, messages: [{ role: 'system', content: 'SYS' }, { role: 'user', content: 'USER' }] });
  });
  it('reads the answer text of each service, and nothing from a broken answer', () => {
    expect(answerText(claude, { content: [{ type: 'text', text: 'a' }, { type: 'text', text: 'b' }] })).toBe('ab');
    expect(answerText(openai, { choices: [{ message: { content: '["x"]' } }] })).toBe('["x"]');
    for (const bad of [null, {}, { choices: [] }, { choices: [{ message: { content: 5 } }] }]) expect(answerText(openai, bad)).toBe('');
    expect(answerText(claude, null)).toBe('');
  });
  it('accepts only a complete service from the database', () => {
    expect(parseAiService({ service: 'openai', model: 'gpt-4o', key: 'abc' })).toEqual({ service: 'openai', model: 'gpt-4o', key: 'abc' });
    for (const bad of [null, {}, { service: 'deepl', model: 'm', key: 'k' }, { service: 'claude', model: '', key: 'k' }, { service: 'claude', model: 'm', key: '' }]) expect(parseAiService(bad)).toBeNull();
  });
  it('uses the saved service, else the old Claude secret, else nothing', async () => {
    expect(await loadAiService(dbWith({ service: 'openai', model: 'gpt-4o', key: 'abc' }), 'old')).toEqual({ service: 'openai', model: 'gpt-4o', key: 'abc' });
    expect(await loadAiService(dbWith(null), 'old')).toEqual({ service: 'claude', model: 'claude-haiku-5-5', key: 'old' });
    expect(await loadAiService(dbWith(null, { message: 'boom' }), 'old')).toEqual({ service: 'claude', model: 'claude-haiku-5-5', key: 'old' });
    expect(await loadAiService(dbWith(null), undefined)).toBeNull();
  });
  it('asks the model and reports a refused request', async () => {
    const seen: string[] = [];
    const ok = (async (url: string) => { seen.push(url); return new Response(JSON.stringify({ choices: [{ message: { content: 'hi' } }] }), { status: 200 }); }) as unknown as typeof fetch;
    expect(await askModel(openai, 's', 'u', ok)).toEqual({ ok: true, text: 'hi' });
    expect(seen).toEqual(['https://api.openai.com/v1/chat/completions']);
    const refused = (async () => new Response('no', { status: 401 })) as unknown as typeof fetch;
    expect(await askModel(claude, 's', 'u', refused)).toEqual({ ok: false });
  });
});
