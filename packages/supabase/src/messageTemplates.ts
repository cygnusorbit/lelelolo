import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { failed, ok, unexpected, type ApiResult } from './result';

const TemplateRowSchema = z.object({ key: z.string(), title_en: z.string(), body_en: z.string() });
const TextRowSchema = z.object({ key: z.string(), title: z.string(), body: z.string(), source: z.enum(['typed', 'machine']) });

/** One message the apps and the server send: its English text. Every other language is a MessageTemplateText. */
export type MessageTemplate = { key: string; titleEn: string; bodyEn: string };
/** One language of one message, with who wrote it: a person (typed) or the translation service (machine). */
export type MessageTemplateText = { key: string; title: string; body: string; source: 'typed' | 'machine' };

/** The Master's side (website: Admin, Message templates). The database says who may do this. */
export const createMessageTemplatesApi = (client: SupabaseClient) => ({
  async listTemplates(): Promise<ApiResult<MessageTemplate[]>> {
    const { data, error } = await client.from('message_templates').select('key, title_en, body_en').order('key');
    if (error) return failed(error);
    const parsed = z.array(TemplateRowSchema).safeParse(data);
    return parsed.success ? ok(parsed.data.map((r) => ({ key: r.key, titleEn: r.title_en, bodyEn: r.body_en }))) : unexpected();
  },
  async listTexts(language: string): Promise<ApiResult<MessageTemplateText[]>> {
    const { data, error } = await client.from('message_template_texts').select('key, title, body, source').eq('language_code', language).order('key');
    if (error) return failed(error);
    const parsed = z.array(TextRowSchema).safeParse(data);
    return parsed.success ? ok(parsed.data) : unexpected();
  },
  async saveTemplate(key: string, titleEn: string, bodyEn: string): Promise<ApiResult<null>> {
    const { error } = await client.rpc('save_message_template', { p_key: key, p_title_en: titleEn, p_body_en: bodyEn });
    return error ? failed(error) : ok(null);
  },
  /** true when written; false when a machine text was not allowed to replace a typed one. */
  async saveText(key: string, language: string, title: string, body: string, source: 'typed' | 'machine' = 'typed'): Promise<ApiResult<boolean>> {
    const { data, error } = await client.rpc('save_message_text', { p_key: key, p_language: language, p_title: title, p_body: body, p_source: source });
    if (error) return failed(error);
    return typeof data === 'boolean' ? ok(data) : unexpected();
  },
  /** One translation per message, same order; null for a message the service could not give or whose {values} did not survive. At most MESSAGE_TRANSLATE_BATCH messages. */
  async translate(items: readonly { key: string; title: string; body: string }[], target: string): Promise<ApiResult<({ title: string; body: string } | null)[]>> {
    const { data, error } = await client.functions.invoke('translate-messages', { body: { items, target } });
    if (error) return failed({ message: 'translation is not available' });
    const parsed = z.object({ translations: z.array(z.object({ title: z.string(), body: z.string() }).nullable()) }).safeParse(data);
    return parsed.success && parsed.data.translations.length === items.length ? ok(parsed.data.translations) : unexpected();
  },
  async removeText(key: string, language: string): Promise<ApiResult<boolean>> {
    const { data, error } = await client.rpc('delete_message_text', { p_key: key, p_language: language });
    if (error) return failed(error);
    return typeof data === 'boolean' ? ok(data) : unexpected();
  },
});
export type MessageTemplatesApi = ReturnType<typeof createMessageTemplatesApi>;

/** How many messages one translate call takes (the function allows the same). */
export const MESSAGE_TRANSLATE_BATCH = 20;
