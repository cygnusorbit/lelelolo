import type { SupabaseClient } from '@supabase/supabase-js';
import { translate } from '@lelelolo/i18n';
import { z } from 'zod';
import { OrderPhotoRowSchema, toOrderPhotoView, type OrderPhotoView } from '@lelelolo/types';
import { failed, ok, type ApiResult } from './result';

export const ORDER_PHOTO_BUCKET = 'order-photos';
export const CHAT_PHOTO_BUCKET = 'chat-photos';
export const MAX_PHOTO_BYTES = 5 * 1024 * 1024;
const SIGNED_URL_SECONDS = 60 * 60;

export type ReadFile = (uri: string) => Promise<ArrayBuffer>;
export const readWithFetch: ReadFile = async (uri) => (await fetch(uri)).arrayBuffer();
export type PhotoKind = 'before' | 'after' | 'proof';
export type OrderPhoto = OrderPhotoView & { url: string | null };

const fileName = (): string => `${Date.now()}-${Math.random().toString(36).slice(2, 10)}.jpg`;

/** Photos for orders (proof, before, after) and for chat. Both buckets are private: pictures are shown through short-lived links. */
export const createPhotosApi = (client: SupabaseClient, readFile: ReadFile = readWithFetch) => {
  const upload = async (bucket: string, folder: string, uri: string): Promise<ApiResult<string>> => {
    let bytes: ArrayBuffer;
    try { bytes = await readFile(uri); } catch { return { ok: false, message: translate('photo.readFailedTake') }; }
    if (bytes.byteLength === 0) return { ok: false, message: translate('photo.empty') };
    if (bytes.byteLength > MAX_PHOTO_BYTES) return { ok: false, message: translate('photo.tooLarge') };
    const path = `${folder}/${fileName()}`;
    const r = await client.storage.from(bucket).upload(path, bytes, { contentType: 'image/jpeg' });
    if (r.error) return { ok: false, message: translate('photo.uploadFailed') };
    return ok(path);
  };

  const signedUrls = async (bucket: string, paths: readonly string[]): Promise<Map<string, string>> => {
    const urls = new Map<string, string>();
    if (paths.length === 0) return urls;
    const { data } = await client.storage.from(bucket).createSignedUrls([...paths], SIGNED_URL_SECONDS);
    for (const item of data ?? []) if (item.path && item.signedUrl) urls.set(item.path, item.signedUrl);
    return urls;
  };

  return {
    /** The vendor adds a photo to an order. The server stamps who took it and counts proof photos. */
    async uploadOrderPhoto(orderId: string, kind: PhotoKind, uri: string, at: { lat: number; lng: number } | null): Promise<ApiResult<null>> {
      const up = await upload(ORDER_PHOTO_BUCKET, orderId, uri);
      if (!up.ok) return up;
      const { error } = await client.rpc('add_order_photo', { p_order: orderId, p_kind: kind, p_path: up.data, p_lat: at?.lat ?? null, p_lng: at?.lng ?? null });
      if (error) {
        void client.storage.from(ORDER_PHOTO_BUCKET).remove([up.data]); // do not leave an unrecorded file behind
        return failed(error);
      }
      return ok(null);
    },

    /** Kitchen / BackStore: a pickup is handed over with a proof photo and, when the customer shows it, their code (migration 0113). */
    async handOver(orderId: string, uri: string, code: string): Promise<ApiResult<null>> {
      const up = await upload(ORDER_PHOTO_BUCKET, orderId, uri);
      if (!up.ok) return up;
      const { error } = await client.rpc('store_hand_over', { p_order: orderId, p_photo: up.data, p_code: code.trim() === '' ? null : code.trim() });
      if (error) {
        void client.storage.from(ORDER_PHOTO_BUCKET).remove([up.data]); // do not leave an unrecorded file behind
        return failed(error);
      }
      return ok(null);
    },

    async listOrderPhotos(orderId: string): Promise<ApiResult<OrderPhoto[]>> {
      const { data, error } = await client.from('order_photos').select('id, order_id, kind, path, taken_at, lat, lng').eq('order_id', orderId).order('taken_at');
      if (error) return failed(error);
      const rows = z.array(OrderPhotoRowSchema).safeParse(data);
      if (!rows.success) return { ok: false, message: translate('err.generic') };
      const views = rows.data.map(toOrderPhotoView);
      const urls = await signedUrls(ORDER_PHOTO_BUCKET, views.map((v) => v.path));
      return ok(views.map((v) => ({ ...v, url: urls.get(v.path) ?? null })));
    },

    uploadChatPhoto: (conversationId: string, uri: string): Promise<ApiResult<string>> => upload(CHAT_PHOTO_BUCKET, conversationId, uri),

    async chatPhotoUrl(path: string): Promise<string | null> {
      return (await signedUrls(CHAT_PHOTO_BUCKET, [path])).get(path) ?? null;
    },
  };
};
export type PhotosApi = ReturnType<typeof createPhotosApi>;
