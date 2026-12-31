import { z } from 'zod';

/** What public.my_country_settings() returns: the basics of the person's Country (website: Admin, Country settings). */
export const CountrySettingsRowSchema = z.object({
  code: z.string(), currency: z.string().regex(/^[A-Z]{3}$/), language: z.enum(['en', 'th']), time_zone: z.string().min(3), phone_code: z.string().regex(/^\+[0-9]{1,4}$/),
  date_format: z.enum(['dmy', 'mdy', 'ymd']), distance_unit: z.enum(['km', 'mi']),
});
export type CountrySettings = {
  code: string; currency: string; language: 'en' | 'th'; timeZone: string; phoneCode: string; dateFormat: 'dmy' | 'mdy' | 'ymd'; distanceUnit: 'km' | 'mi';
};

/** null when the data is not what the database promises. */
export const parseCountrySettings = (data: unknown): CountrySettings | null => {
  const row = CountrySettingsRowSchema.safeParse(data);
  if (!row.success) return null;
  const r = row.data;
  return { code: r.code, currency: r.currency, language: r.language, timeZone: r.time_zone, phoneCode: r.phone_code, dateFormat: r.date_format, distanceUnit: r.distance_unit };
};

/** One row of app_countries(): a Country a customer can pick, and where Look Around starts there. */
export const CountryOptionRowSchema = z.object({ id: z.string().uuid(), code: z.string(), name: z.string(), currency: z.string(), lat: z.number().nullable(), lng: z.number().nullable(), mine: z.boolean() });
export const CountryNameRowSchema = z.object({ entity_id: z.string().uuid(), field: z.string(), text_value: z.string() });
export type CountryOption = { id: string; code: string; name: string; currency: string; center: { lat: number; lng: number } | null; mine: boolean };
export const toCountryOption = (r: z.infer<typeof CountryOptionRowSchema>, translated?: string): CountryOption => ({
  id: r.id, code: r.code, name: translated || r.name, currency: r.currency, center: r.lat !== null && r.lng !== null ? { lat: r.lat, lng: r.lng } : null, mine: r.mine,
});

// One copy for the whole app, like the active language: the apps and the website load it once and every formatter reads it.
let current: CountrySettings | null = null;
const listeners = new Set<() => void>();
export const getCountrySettings = (): CountrySettings | null => current;
export const setCountrySettings = (settings: CountrySettings | null): void => { current = settings; listeners.forEach((l) => l()); };
export const subscribeCountrySettings = (listener: () => void): (() => void) => { listeners.add(listener); return () => { listeners.delete(listener); }; };

/** The currency of the person's Country, or null until the settings are loaded. */
export const activeCurrency = (): string | null => current?.currency ?? null;
/** The time zone of this phone or browser: only used until the Country's settings are known. */
export const deviceTimeZone = (): string => Intl.DateTimeFormat().resolvedOptions().timeZone;
/** The person's territory's time zone when known, otherwise this device's own. */
export const activeTimeZone = (): string => current?.timeZone ?? deviceTimeZone();
