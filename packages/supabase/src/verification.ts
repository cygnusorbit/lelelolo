import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { translate } from '@lelelolo/i18n';
import {
  DocumentRowSchema, checkDocumentFile, parseDocumentList, toDocumentView, type DocumentView, type PrivacyLevel,
} from '@lelelolo/types';
import { readWithFetch, type ReadFile } from './photos';
import { failed, ok, unexpected, type ApiResult } from './result';

export const DOCUMENT_BUCKET = 'vendor-documents';
const SIGNED_URL_SECONDS = 10 * 60;

const RequirementsRowSchema = z.object({
  id: z.string(), name: z.string(), required_documents: z.array(z.string()), disclaimer_en: z.string().nullable(), disclaimer_th: z.string().nullable(), privacy_level: z.enum(['standard', 'private']),
});
export type CategoryRequirements = { id: string; name: string; documents: string[]; disclaimerEn: string; disclaimerTh: string; privacy: PrivacyLevel };

const QueueRowSchema = DocumentRowSchema.extend({ vendors: z.object({ shop_name: z.string().nullable() }).nullable() });
export type QueueItem = DocumentView & { vendorId: string; shopName: string };

const MIME_BY_EXT: Readonly<Record<string, string>> = { jpg: 'image/jpeg', jpeg: 'image/jpeg', png: 'image/png', webp: 'image/webp', pdf: 'application/pdf' };

/** Provider documents, the franchise review queue and the Master's per-category requirements (Phase 21B). */
export const createVerificationApi = (client: SupabaseClient, readFile: ReadFile = readWithFetch) => {
  const call = async (fn: string, args: Record<string, unknown>): Promise<ApiResult<null>> => {
    const { error } = await client.rpc(fn, args);
    return error ? failed(error) : ok(null);
  };
  return {
    /** What a provider's category asks for. */
    async myRequirements(vendorId: string): Promise<ApiResult<string[]>> {
      const { data, error } = await client.from('vendors').select('categories(required_documents)').eq('id', vendorId).maybeSingle();
      if (error) return failed(error);
      const parsed = z.object({ categories: z.object({ required_documents: z.array(z.string()) }).nullable() }).safeParse(data ?? { categories: null });
      return parsed.success ? ok(parsed.data.categories?.required_documents ?? []) : unexpected();
    },
    async myDocuments(vendorId: string): Promise<ApiResult<DocumentView[]>> {
      const { data, error } = await client.from('vendor_documents').select('id, vendor_id, franchise_id, label, path, status, reason, created_at').eq('vendor_id', vendorId).order('label');
      if (error) return failed(error);
      const parsed = z.array(DocumentRowSchema).safeParse(data ?? []);
      return parsed.success ? ok(parsed.data.map(toDocumentView)) : unexpected();
    },
    /** Uploads one file into the provider's private folder, then records it against the named requirement. */
    async submit(userId: string, label: string, uri: string, type: string): Promise<ApiResult<null>> {
      let bytes: ArrayBuffer;
      try { bytes = await readFile(uri); } catch { return { ok: false, message: translate('photo.readFailedPick') }; }
      const checked = checkDocumentFile(type, bytes.byteLength);
      if (!checked.ok) return { ok: false, message: translate(checked.problem === 'type' ? 'doc.badType' : checked.problem === 'size' ? 'photo.tooLarge' : 'photo.empty') };
      const path = `${userId}/${Date.now()}-${Math.random().toString(36).slice(2, 8)}.${checked.ext}`;
      const up = await client.storage.from(DOCUMENT_BUCKET).upload(path, bytes, { contentType: type, upsert: false });
      if (up.error) return { ok: false, message: translate('photo.uploadFailed') };
      return call('submit_vendor_document', { p_label: label, p_path: path });
    },
    /** Documents waiting for a decision in the signed-in reviewer's area (RLS limits the rows). */
    async queue(): Promise<ApiResult<QueueItem[]>> {
      const { data, error } = await client.from('vendor_documents').select('id, vendor_id, franchise_id, label, path, status, reason, created_at, vendors(shop_name)').eq('status', 'pending').order('created_at');
      if (error) return failed(error);
      const parsed = z.array(QueueRowSchema).safeParse(data ?? []);
      if (!parsed.success) return unexpected();
      return ok(parsed.data.map((r) => ({ ...toDocumentView(r), vendorId: r.vendor_id, shopName: r.vendors?.shop_name ?? '' })));
    },
    /** A short-lived link so a reviewer can open a private file. */
    async viewUrl(path: string): Promise<ApiResult<{ url: string; isPdf: boolean }>> {
      const { data, error } = await client.storage.from(DOCUMENT_BUCKET).createSignedUrl(path, SIGNED_URL_SECONDS);
      if (error || !data) return { ok: false, message: translate('doc.openFailed') };
      const ext = path.split('.').pop()?.toLowerCase() ?? '';
      return ok({ url: data.signedUrl, isPdf: MIME_BY_EXT[ext] === 'application/pdf' });
    },
    review: (documentId: string, approve: boolean, reason: string): Promise<ApiResult<null>> => call('review_vendor_document', { p_document: documentId, p_approve: approve, p_reason: approve ? null : reason.trim() }),
    async listCategories(): Promise<ApiResult<CategoryRequirements[]>> {
      const { data, error } = await client.from('categories').select('id, name, required_documents, disclaimer_en, disclaimer_th, privacy_level').order('name');
      if (error) return failed(error);
      const parsed = z.array(RequirementsRowSchema).safeParse(data ?? []);
      if (!parsed.success) return unexpected();
      return ok(parsed.data.map((r) => ({ id: r.id, name: r.name, documents: r.required_documents, disclaimerEn: r.disclaimer_en ?? '', disclaimerTh: r.disclaimer_th ?? '', privacy: r.privacy_level })));
    },
    /** Master only. `documentsText` is one name per line. */
    async setRequirements(categoryId: string, documentsText: string, disclaimerEn: string, disclaimerTh: string, privacy: PrivacyLevel): Promise<ApiResult<null>> {
      const list = parseDocumentList(documentsText);
      if (!list.ok) return { ok: false, message: translate('err.categoryInvalid') };
      return call('set_category_requirements', { p_category: categoryId, p_documents: list.names, p_disclaimer_en: disclaimerEn.trim() || null, p_disclaimer_th: disclaimerTh.trim() || null, p_privacy: privacy });
    },
  };
};
export type VerificationApi = ReturnType<typeof createVerificationApi>;
