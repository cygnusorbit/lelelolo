import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createVerificationApi } from './verification';
import { createShopFrontApi } from './shopfront';
import { createTranslator, setActiveTranslator } from '@lelelolo/i18n';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const fake = (res: { data?: unknown; error?: { message: string } | null }, upload: { error: { message: string } | null } = { error: null }) => {
  const spy = vi.fn();
  const done = { data: res.data ?? null, error: res.error ?? null };
  const chain: Record<string, unknown> = {};
  const handler: ProxyHandler<Record<string, unknown>> = {
    get: (_t, prop: string) => (prop === 'then' ? (r: (v: unknown) => void) => r(done) : (...a: unknown[]) => { spy(prop, ...a); return new Proxy(chain, handler); }),
  };
  const client = {
    from: (t: string) => { spy('from', t); return new Proxy(chain, handler); },
    rpc: (n: string, a: unknown) => { spy('rpc', n, a); return Promise.resolve(done); },
    storage: { from: (b: string) => ({
      upload: (p: string, _bytes: unknown, o: unknown) => { spy('upload', b, p, o); return Promise.resolve(upload); },
      createSignedUrl: (p: string) => Promise.resolve({ data: { signedUrl: `https://x/${p}?t=1` }, error: null }),
      getPublicUrl: (p: string) => ({ data: { publicUrl: `https://x/${b}/${p}` } }),
    }) },
  } as unknown as SupabaseClient;
  return { client, spy };
};
const bytes = (n: number) => async () => new ArrayBuffer(n);

describe('verification api', () => {
  it('uploads into the private folder and then records the document', async () => {
    const { client, spy } = fake({});
    const r = await createVerificationApi(client, bytes(100)).submit(ID, 'Licence', 'file://a', 'application/pdf');
    expect(r.ok).toBe(true);
    const up = spy.mock.calls.find((c) => c[0] === 'upload');
    expect(up?.[1]).toBe('vendor-documents');
    expect(String(up?.[2])).toMatch(new RegExp(`^${ID}/\\d+-[a-z0-9]+\\.pdf$`));
    expect(spy).toHaveBeenCalledWith('rpc', 'submit_vendor_document', { p_label: 'Licence', p_path: up?.[2] });
  });
  it('refuses a wrong type, an empty file or a big file before uploading', async () => {
    const { client, spy } = fake({});
    expect((await createVerificationApi(client, bytes(10)).submit(ID, 'L', 'f', 'image/gif')).ok).toBe(false);
    expect((await createVerificationApi(client, bytes(0)).submit(ID, 'L', 'f', 'image/png')).ok).toBe(false);
    expect((await createVerificationApi(client, bytes(6 * 1024 * 1024)).submit(ID, 'L', 'f', 'image/png')).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });
  it('does not record a document when the upload fails', async () => {
    const { client, spy } = fake({}, { error: { message: 'x' } });
    expect((await createVerificationApi(client, bytes(10)).submit(ID, 'L', 'f', 'image/png')).ok).toBe(false);
    expect(spy.mock.calls.some((c) => c[0] === 'rpc')).toBe(false);
  });
  it('reviews: an approval sends no reason, a rejection sends a trimmed one', async () => {
    const { client, spy } = fake({});
    const api = createVerificationApi(client);
    await api.review(ID, true, 'ignored');
    expect(spy).toHaveBeenLastCalledWith('rpc', 'review_vendor_document', { p_document: ID, p_approve: true, p_reason: null });
    await api.review(ID, false, '  Blurry  ');
    expect(spy).toHaveBeenLastCalledWith('rpc', 'review_vendor_document', { p_document: ID, p_approve: false, p_reason: 'Blurry' });
  });
  it('reads the queue with shop names', async () => {
    const row = { id: ID, vendor_id: ID, franchise_id: ID, label: 'Licence', path: `${ID}/a.png`, status: 'pending', reason: null, created_at: '2026-01-01', vendors: { shop_name: 'Fast Fix' } };
    const r = await createVerificationApi(fake({ data: [row] }).client).queue();
    expect(r).toEqual({ ok: true, data: [{ id: ID, label: 'Licence', path: `${ID}/a.png`, status: 'pending', reason: null, vendorId: ID, shopName: 'Fast Fix' }] });
  });
  it('makes a short-lived link and tells PDFs apart', async () => {
    const api = createVerificationApi(fake({}).client);
    expect(await api.viewUrl('a/b.pdf')).toEqual({ ok: true, data: { url: 'https://x/a/b.pdf?t=1', isPdf: true } });
    expect((await api.viewUrl('a/b.png'))).toMatchObject({ ok: true, data: { isPdf: false } });
  });
  it('saves category requirements: names cleaned, blanks sent as null, bad lists never leave the app', async () => {
    const { client, spy } = fake({});
    const api = createVerificationApi(client);
    await api.setRequirements(ID, ' Licence \n\nLicence\nInsurance', ' ', 'private');
    expect(spy).toHaveBeenCalledWith('rpc', 'set_category_requirements', { p_category: ID, p_documents: ['Licence', 'Insurance'], p_disclaimer_en: null, p_privacy: 'private' });
    spy.mockClear();
    expect((await api.setRequirements(ID, 'x', '', 'standard')).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });
  it('lists categories and my requirements', async () => {
    const cat = { id: ID, name: 'Dentist', required_documents: ['Licence'], disclaimer_en: null, privacy_level: 'private' };
    expect(await createVerificationApi(fake({ data: [cat] }).client).listCategories()).toEqual({ ok: true, data: [{ id: ID, name: 'Dentist', documents: ['Licence'], disclaimerEn: '', privacy: 'private' }] });
    expect(await createVerificationApi(fake({ data: { categories: { required_documents: ['A'] } } }).client).myRequirements(ID)).toEqual({ ok: true, data: ['A'] });
    expect(await createVerificationApi(fake({ data: null }).client).myRequirements(ID)).toEqual({ ok: true, data: [] });
  });
});

describe('shop images', () => {
  it('uploads a logo into the own folder and records it', async () => {
    const { client, spy } = fake({});
    const r = await createShopFrontApi(client, bytes(50)).uploadImage(ID, 'logo', 'file://a');
    expect(r.ok).toBe(true);
    const up = spy.mock.calls.find((c) => c[0] === 'upload');
    expect(up?.[1]).toBe('vendor-photos');
    expect(String(up?.[2])).toMatch(new RegExp(`^${ID}/logo-\\d+\\.jpg$`));
    expect(spy).toHaveBeenCalledWith('rpc', 'set_vendor_image', { p_kind: 'logo', p_path: up?.[2] });
  });
  it('refuses empty and oversized pictures before uploading', async () => {
    const { client, spy } = fake({});
    expect((await createShopFrontApi(client, bytes(0)).uploadImage(ID, 'banner', 'f')).ok).toBe(false);
    expect((await createShopFrontApi(client, bytes(6 * 1024 * 1024)).uploadImage(ID, 'banner', 'f')).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });
  it('removes an image by sending a null path, and builds public links', async () => {
    const { client, spy } = fake({});
    const api = createShopFrontApi(client);
    await api.clearImage('banner');
    expect(spy).toHaveBeenCalledWith('rpc', 'set_vendor_image', { p_kind: 'banner', p_path: null });
    expect(api.imageUrl('a/b.jpg')).toBe('https://x/vendor-photos/a/b.jpg');
  });
  it('reads the public info of a shop', async () => {
    const row = { verified: true, logo_path: 'a/l.jpg', banner_path: null, categories: { disclaimer_en: 'Care' } };
    expect(await createShopFrontApi(fake({ data: row }).client).publicInfo(ID)).toEqual({ ok: true, data: { verified: true, founding: false, logoPath: 'a/l.jpg', bannerPath: null, disclaimerEn: 'Care', categoryId: null, disclaimerOther: null } });
  });
  describe('the disclaimer in another language', () => {
    const CAT = '123e4567-e89b-12d3-a456-426614174099';
    const row = { verified: true, logo_path: null, banner_path: null, categories: { id: CAT, disclaimer_en: 'Care' } };
    const clientWith = (rpcAnswer: { data: unknown; error: { message: string } | null }) => {
      const rpc = vi.fn(() => Promise.resolve(rpcAnswer));
      const chain: Record<string, unknown> = { select: () => chain, eq: () => chain, maybeSingle: () => Promise.resolve({ data: row, error: null }) };
      return { client: { from: () => chain, rpc } as unknown as SupabaseClient, rpc };
    };
    it('adds the translated disclaimer when the person uses a language other than English', async () => {
      setActiveTranslator('en', createTranslator('en'), 'vi');
      const { client, rpc } = clientWith({ data: [{ entity_id: CAT, field: 'body', text_value: 'Lưu ý' }], error: null });
      const r = await createShopFrontApi(client).publicInfo(ID);
      expect(rpc).toHaveBeenCalledWith('my_category_disclaimers', { p_ids: [CAT], p_language: 'vi' });
      expect(r.ok && r.data.disclaimerOther).toBe('Lưu ý');
      setActiveTranslator('en', createTranslator('en'));
    });
    it('keeps the English text when the lookup fails, and asks nothing for English', async () => {
      setActiveTranslator('en', createTranslator('en'), 'vi');
      const failing = clientWith({ data: null, error: { message: 'offline' } });
      const r = await createShopFrontApi(failing.client).publicInfo(ID);
      expect(r.ok && r.data.disclaimerOther).toBeNull();
      setActiveTranslator('en', createTranslator('en'));
      const english = clientWith({ data: [], error: null });
      await createShopFrontApi(english.client).publicInfo(ID);
      expect(english.rpc).not.toHaveBeenCalled();
    });
  });
});
