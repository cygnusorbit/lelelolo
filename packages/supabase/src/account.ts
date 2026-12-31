import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import {
  AccountSettingsRowSchema, BrandRowSchema, EmergencyContactRowSchema, ProfileRowSchema, PromoRowSchema, SavedPlaceRowSchema,
  RouteResultSchema, routingPosition, toAccountSettings, toBrand, toMyProfile, toPromoView, toSavedPlace,
  type AccountSettings, type Brand, type TranslatedTexts, type EmergencyContact, type MyProfile, type PlaceDraft, type ProfileDraft, type PromoView, type RouteResult, type SavedPlace,
} from '@lelelolo/types';
import { getContentLanguage, translate } from '@lelelolo/i18n';
import { createContentTextsApi } from './contentTexts';
import { MAX_PHOTO_BYTES, readWithFetch, type ReadFile } from './photos';
import { failed, ok, unexpected, type ApiResult } from './result';

export const AVATAR_BUCKET = 'avatars';

/** Account, Saved Places, Safety Centre and home promos (migration 0022). Reads go to tables the person may see; writes go through database functions. */
export const createAccountApi = (client: SupabaseClient, getUserId: () => string | null, readFile: ReadFile = readWithFetch) => {
  const call = async (fn: string, args?: Record<string, unknown>): Promise<ApiResult<null>> => {
    const { error } = await client.rpc(fn, args);
    return error ? failed(error) : ok(null);
  };
  const callId = async (fn: string, args: Record<string, unknown>): Promise<ApiResult<string>> => {
    const { data, error } = await client.rpc(fn, args);
    if (error) return failed(error);
    return typeof data === 'string' ? ok(data) : unexpected();
  };
  return {
    async profile(): Promise<ApiResult<MyProfile>> {
      const userId = getUserId();
      if (!userId) return unexpected();
      const { data, error } = await client.from('profiles').select('display_name, phone, email, preferred_payment, avatar_path').eq('id', userId).maybeSingle();
      if (error) return failed(error);
      const parsed = ProfileRowSchema.safeParse(data);
      return parsed.success ? ok(toMyProfile(parsed.data)) : unexpected();
    },
    avatarUrl: (path: string): string => client.storage.from(AVATAR_BUCKET).getPublicUrl(path).data.publicUrl,
    /** Uploads the picked picture into the person's own folder and records it on the profile. Resolves to the stored path. */
    async uploadAvatar(uri: string): Promise<ApiResult<string>> {
      const userId = getUserId();
      if (!userId) return unexpected();
      let bytes: ArrayBuffer;
      try { bytes = await readFile(uri); } catch { return { ok: false, message: translate('photo.readFailedPick') }; }
      if (bytes.byteLength === 0) return { ok: false, message: translate('photo.empty') };
      if (bytes.byteLength > MAX_PHOTO_BYTES) return { ok: false, message: translate('photo.tooLarge') };
      const path = `${userId}/me-${Date.now()}.jpg`;
      const up = await client.storage.from(AVATAR_BUCKET).upload(path, bytes, { contentType: 'image/jpeg', upsert: true });
      if (up.error) return { ok: false, message: translate('photo.uploadFailed') };
      const { error } = await client.rpc('set_my_avatar', { p_path: path });
      return error ? failed(error) : ok(path);
    },
    clearAvatar: (): Promise<ApiResult<null>> => call('set_my_avatar', { p_path: null }),
    updateProfile: (d: ProfileDraft): Promise<ApiResult<null>> =>
      call('update_my_profile', { p_name: d.name.trim() === '' ? null : d.name.trim(), p_email: d.email.trim() === '' ? null : d.email.trim(), p_preferred_payment: d.preferredPayment }),

    async places(): Promise<ApiResult<SavedPlace[]>> {
      const { data, error } = await client.from('saved_places').select('id, kind, label, address, note, lat, lng').order('created_at');
      if (error) return failed(error);
      const parsed = z.array(SavedPlaceRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toSavedPlace)) : unexpected();
    },
    savePlace: (d: PlaceDraft): Promise<ApiResult<string>> => (d.location === null ? Promise.resolve(unexpected()) : callId('save_place', {
      p_id: d.id, p_kind: d.kind, p_label: d.label.trim(), p_address: d.address.trim(), p_note: d.note.trim(), p_lat: d.location.lat, p_lng: d.location.lng,
    })),
    deletePlace: (id: string): Promise<ApiResult<null>> => call('delete_place', { p_id: id }),

    async contacts(): Promise<ApiResult<EmergencyContact[]>> {
      const { data, error } = await client.from('emergency_contacts').select('id, name, phone').order('created_at');
      if (error) return failed(error);
      const parsed = z.array(EmergencyContactRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    saveContact: (id: string | null, name: string, phone: string): Promise<ApiResult<string>> => callId('save_emergency_contact', { p_id: id, p_name: name.trim(), p_phone: phone.trim() }),
    deleteContact: (id: string): Promise<ApiResult<null>> => call('delete_emergency_contact', { p_id: id }),

    async settings(): Promise<ApiResult<AccountSettings>> {
      const { data, error } = await client.from('account_settings').select('police_number, ambulance_number, support_phone, support_email, max_saved_places, max_emergency_contacts').maybeSingle();
      if (error) return failed(error);
      const parsed = AccountSettingsRowSchema.safeParse(data);
      return parsed.success ? ok(toAccountSettings(parsed.data)) : unexpected();
    },
    /** Records an SOS for the franchise team and the Master. The location is optional (the phone may not know it). */
    raiseSos: (orderId: string | null, here: { lat: number; lng: number } | null): Promise<ApiResult<string>> =>
      callId('raise_sos', { p_order: orderId, p_lat: here?.lat ?? null, p_lng: here?.lng ?? null }),

    /** The public link of a promo picture. */
    promoPictureUrl(path: string): string {
      return client.storage.from('promo-pictures').getPublicUrl(path).data.publicUrl;
    },
    async promos(visitorCountry: string | null = null): Promise<ApiResult<PromoView[]>> {
      const { data, error } = await client.rpc('my_home_promos', { p_country: visitorCountry });
      if (error) return failed(error);
      const parsed = z.array(PromoRowSchema).safeParse(data);
      if (!parsed.success) return unexpected();
      const language = getContentLanguage();
      // A failed lookup only means the texts show in English; the promos themselves still show.
      const texts = await createContentTextsApi(client).promoTexts(parsed.data.map((r) => r.id), language);
      const byId = texts.ok ? texts.data : new Map<string, TranslatedTexts>();
      return ok(parsed.data.map((r) => toPromoView(r, byId.get(r.id), language)));
    },

    /** The caller's franchise brand, or null while their franchise is on the Standard plan (the apps then show the platform's own brand). */
    async brand(): Promise<ApiResult<(Brand & { logoUrl: string | null }) | null>> {
      const { data, error } = await client.rpc('get_brand');
      if (error) return failed(error);
      const parsed = z.array(BrandRowSchema).safeParse(data);
      if (!parsed.success) return unexpected();
      const row = parsed.data[0];
      if (!row) return ok(null);
      const brand = toBrand(row);
      return ok({ ...brand, logoUrl: brand.logoPath ? client.storage.from('franchise-logos').getPublicUrl(brand.logoPath).data.publicUrl : null });
    },
    /** Moves the customer to the franchise that covers where they are. Only a rounded position is sent, and the server does not store it. */
    async routeMe(here: { lat: number; lng: number }): Promise<ApiResult<RouteResult>> {
      const p = routingPosition(here);
      const { data, error } = await client.rpc('route_me', { p_lat: p.lat, p_lng: p.lng });
      if (error) return failed(error);
      const parsed = RouteResultSchema.safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
  };
};
export type AccountApi = ReturnType<typeof createAccountApi>;
