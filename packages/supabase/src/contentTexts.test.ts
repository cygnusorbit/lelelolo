import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createContentTextsApi } from './contentTexts';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const fake = (res: { data?: unknown; error?: { message: string } }) => {
  const rpc = vi.fn(() => Promise.resolve({ data: res.data ?? null, error: res.error ?? null }));
  return { client: { rpc } as unknown as SupabaseClient, rpc };
};

describe('content texts api', () => {
  it('asks nothing for English or no promos, and reads Thai like any other language', async () => {
    const { client, rpc } = fake({ data: [] });
    const api = createContentTextsApi(client);
    expect((await api.promoTexts([ID], 'en')).ok).toBe(true);
    expect((await api.promoTexts([], 'vi')).ok).toBe(true);
    expect((await api.noticeTexts('en')).ok).toBe(true);
    expect(rpc).not.toHaveBeenCalled();
    expect((await api.promoTexts([ID], 'th')).ok).toBe(true);
    expect(rpc).toHaveBeenCalledWith('my_promo_translations', { p_ids: [ID], p_language: 'th' });
  });
  it('reads the promo texts of another language', async () => {
    const { client, rpc } = fake({ data: [{ entity_id: ID, field: 'title', text_value: 'Xin chào' }] });
    const r = await createContentTextsApi(client).promoTexts([ID], 'vi');
    expect(rpc).toHaveBeenCalledWith('my_promo_translations', { p_ids: [ID], p_language: 'vi' });
    expect(r.ok && r.data.get(ID)).toEqual({ title: 'Xin chào' });
  });
  it('reads the category disclaimers of another language (Thai included), and nothing for English', async () => {
    const { client, rpc } = fake({ data: [{ entity_id: ID, field: 'body', text_value: 'Lưu ý' }] });
    const api = createContentTextsApi(client);
    const r = await api.categoryTexts([ID], 'vi');
    expect(rpc).toHaveBeenCalledWith('my_category_disclaimers', { p_ids: [ID], p_language: 'vi' });
    expect(r.ok && r.data.get(ID)).toEqual({ body: 'Lưu ý' });
    rpc.mockClear();
    expect((await api.categoryTexts([ID], 'en')).ok).toBe(true);
    expect((await api.categoryTexts([], 'vi')).ok).toBe(true);
    expect(rpc).not.toHaveBeenCalled();
  });
  it('reads every category name, Thai included, and nothing for English', async () => {
    const { client, rpc } = fake({ data: [{ entity_id: ID, field: 'title', text_value: 'Ống nước' }] });
    const api = createContentTextsApi(client);
    const r = await api.categoryNames('th');
    expect(rpc).toHaveBeenCalledWith('my_category_names', { p_language: 'th' });
    expect(r.ok && r.data.get(ID)).toEqual({ title: 'Ống nước' });
    rpc.mockClear();
    expect((await api.categoryNames('en')).ok).toBe(true);
    expect(rpc).not.toHaveBeenCalled();
  });
  it('reads the notice texts and reports a bad answer or an error as a failure', async () => {
    const good = fake({ data: [{ entity_id: ID, field: 'body', text_value: 'Nội dung' }] });
    const r = await createContentTextsApi(good.client).noticeTexts('vi');
    expect(good.rpc).toHaveBeenCalledWith('my_notice_translations', { p_language: 'vi' });
    expect(r.ok && r.data.get(ID)).toEqual({ body: 'Nội dung' });
    expect((await createContentTextsApi(fake({ data: [{ nope: 1 }] }).client).noticeTexts('vi')).ok).toBe(false);
    expect((await createContentTextsApi(fake({ error: { message: 'boom' } }).client).noticeTexts('vi')).ok).toBe(false);
  });
});
