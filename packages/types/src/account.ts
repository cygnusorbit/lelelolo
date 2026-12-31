import { z } from 'zod';
import { getContentLanguage, labelMap, type Translate, type TranslationKey } from '@lelelolo/i18n';
import { translatedFor, type TranslatedTexts } from './contentTexts';
import { paymentMethods, type PaymentMethodValue } from './domain';

// Account, Saved Places, Safety Centre and home promos (migration 0022). Rows are checked here before any screen uses them.

// ----- Profile -----
export const ProfileRowSchema = z.object({
  display_name: z.string().nullable(), phone: z.string().nullable(), email: z.string().nullable(), preferred_payment: z.enum(paymentMethods).nullable(), avatar_path: z.string().nullable().optional(),
});
export type MyProfile = { name: string | null; phone: string | null; email: string | null; preferredPayment: PaymentMethodValue | null; avatarPath: string | null };
export const toMyProfile = (r: z.infer<typeof ProfileRowSchema>): MyProfile => ({ name: r.display_name, phone: r.phone, email: r.email, preferredPayment: r.preferred_payment, avatarPath: r.avatar_path ?? null });
export type ProfileDraft = { name: string; email: string; preferredPayment: PaymentMethodValue | null };

export const NAME_MAX = 60;
const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
/** The same rules as update_my_profile, so the person sees the problem before sending. Empty fields are allowed (they clear the value). */
export const profileProblem = (d: ProfileDraft): TranslationKey | null => {
  if (d.name.trim().length > NAME_MAX) return 'err.nameBad';
  const email = d.email.trim();
  if (email !== '' && (email.length > 254 || !EMAIL.test(email))) return 'err.email';
  return null;
};
/** First letter for the round profile picture placeholder. */
export const initialOf = (name: string | null): string => (name ? Array.from(name.trim())[0]?.toUpperCase() ?? '' : '');

// ----- Saved places -----
export const placeKinds = ['home', 'work', 'other'] as const;
export type PlaceKind = (typeof placeKinds)[number];
export const placeKindLabel = labelMap({ home: 'place.kind.home', work: 'place.kind.work', other: 'place.kind.other' });

export const SavedPlaceRowSchema = z.object({
  id: z.string().uuid(), kind: z.enum(placeKinds), label: z.string(), address: z.string(), note: z.string(), lat: z.number(), lng: z.number(),
});
export type SavedPlace = { id: string; kind: PlaceKind; label: string; address: string; note: string; location: { lat: number; lng: number } };
export const toSavedPlace = (r: z.infer<typeof SavedPlaceRowSchema>): SavedPlace => ({ id: r.id, kind: r.kind, label: r.label, address: r.address, note: r.note, location: { lat: r.lat, lng: r.lng } });
export type PlaceDraft = { id: string | null; kind: PlaceKind; label: string; address: string; note: string; location: { lat: number; lng: number } | null };

export const PLACE_LABEL_MAX = 40;
export const PLACE_TEXT_MAX = 200;
export const placeProblem = (d: PlaceDraft, places: readonly SavedPlace[]): TranslationKey | null => {
  if (d.label.trim() === '') return 'place.err.name';
  if (d.label.trim().length > PLACE_LABEL_MAX || d.address.trim().length > PLACE_TEXT_MAX || d.note.trim().length > PLACE_TEXT_MAX) return 'place.err.long';
  if (d.location === null) return 'place.err.location';
  if (d.kind !== 'other' && places.some((p) => p.kind === d.kind && p.id !== d.id)) return d.kind === 'home' ? 'place.err.homeTaken' : 'place.err.workTaken';
  return null;
};
/** Home first, then Work, then the others by name: the order Grab uses. */
export const sortPlaces = (places: readonly SavedPlace[]): SavedPlace[] =>
  [...places].sort((a, b) => placeKinds.indexOf(a.kind) - placeKinds.indexOf(b.kind) || a.label.localeCompare(b.label));

// ----- Emergency contacts and account settings -----
export const EmergencyContactRowSchema = z.object({ id: z.string().uuid(), name: z.string(), phone: z.string() });
export type EmergencyContact = z.infer<typeof EmergencyContactRowSchema>;

export const AccountSettingsRowSchema = z.object({
  police_number: z.string(), ambulance_number: z.string(), support_phone: z.string().nullable(), support_email: z.string().nullable(),
  max_saved_places: z.number().int(), max_emergency_contacts: z.number().int(),
});
export type AccountSettings = { policeNumber: string; ambulanceNumber: string; supportPhone: string | null; supportEmail: string | null; maxSavedPlaces: number; maxEmergencyContacts: number };
export const toAccountSettings = (r: z.infer<typeof AccountSettingsRowSchema>): AccountSettings => ({
  policeNumber: r.police_number, ambulanceNumber: r.ambulance_number, supportPhone: r.support_phone, supportEmail: r.support_email,
  maxSavedPlaces: r.max_saved_places, maxEmergencyContacts: r.max_emergency_contacts,
});

/** The text an SOS message to emergency contacts carries: who, and a map link when the phone knows where it is. */
export const sosMessage = (name: string | null, here: { lat: number; lng: number } | null, t: Translate): string => {
  const who = name && name.trim() !== '' ? name.trim() : t('safety.sos.someone');
  const where = here ? ` https://maps.google.com/?q=${here.lat.toFixed(5)},${here.lng.toFixed(5)}` : '';
  return `${t('safety.sos.message', { name: who })}${where}`;
};
/** A phone number as a tel: or sms: link: digits and a leading + only. */
export const dialable = (phone: string): string => phone.replace(/[^\d+]/g, '');

// ----- Home promos -----
export const promoActions = ['look_around', 'request_now', 'rewards', 'invite', 'affiliate', 'category'] as const;
export type PromoAction = (typeof promoActions)[number];
export const PromoRowSchema = z.object({
  id: z.string().uuid(), franchise_id: z.string().uuid().nullable(), title_en: z.string(), body_en: z.string(),
  action: z.enum(promoActions), category_id: z.string().uuid().nullable(), starts_at: z.string(), ends_at: z.string().nullable(), sort_order: z.number().int(), active: z.boolean(),
  picture_en_path: z.string().nullish(), picture_th_path: z.string().nullish(), placement: z.enum(['promo', 'hero']).default('promo'), background_color: z.string().nullish(), country_id: z.string().uuid().nullish(),
});
export type PromoRow = z.infer<typeof PromoRowSchema>;
export type PromoView = { id: string; title: string; body: string; action: PromoAction; categoryId: string | null; placement: 'promo' | 'hero'; /** Banner background (hex), or null for the app's own. */ background: string | null; /** Whose promo it is: a franchise's own comes before its Country's, and that before everyone's. */ audience: 'franchise' | 'country' | 'everyone'; /** Path in the public promo-pictures bucket: the Thai picture in Thai when there is one, else the English one. */ picturePath: string | null };
/** The promo in the phone's language: the translated text when there is one (Thai included), else English. */
export const toPromoView = (r: PromoRow, translated?: TranslatedTexts, language: string = getContentLanguage()): PromoView => {
  const thai = language === 'th';
  const other = translatedFor(language, translated);
  return { id: r.id, title: other?.title || r.title_en, body: other?.body || r.body_en, action: r.action, categoryId: r.category_id, placement: r.placement, background: r.background_color ?? null, audience: r.franchise_id ? 'franchise' : r.country_id ? 'country' : 'everyone', picturePath: (thai ? r.picture_th_path : null) ?? r.picture_en_path ?? null };
};

// ----- SOS alerts (website) -----
export const SosAlertRowSchema = z.object({
  id: z.string().uuid(), user_id: z.string().uuid(), franchise_id: z.string().uuid().nullable(), order_id: z.string().uuid().nullable(),
  lat: z.number().nullable(), lng: z.number().nullable(), status: z.enum(['open', 'closed']), note: z.string().nullable(), created_at: z.string(), handled_at: z.string().nullable(),
});
export type SosAlertRow = z.infer<typeof SosAlertRowSchema>;
