import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { parsePalette, parseTypography, type Palette, type Typography, parseLook, type Look } from '@lelelolo/tokens';
import { CountryNameRowSchema, CountryOptionRowSchema, LookRowSchema, toCountryOption, toLookInput, type CountryOption, LanguageRowSchema, toLanguageOption, type LanguageOption, parseCountrySettings, type CountrySettings, AppearanceRowSchema, toPaletteInput, toTypographyInput, toWidgetSetting, TypographyRowSchema, WidgetRowSchema, type HomeApp, type WidgetSetting } from '@lelelolo/types';
import { isLanguageCode } from '@lelelolo/i18n';
import { failed, ok, unexpected, type ApiResult } from './result';

export const createAppearanceApi = (client: SupabaseClient) => ({
  /** The colours for this user: their white-label franchise's, otherwise the platform's. null when none are stored or they fail the checks. */
  async palette(visitorCountry: string | null = null): Promise<ApiResult<Palette | null>> {
    const { data, error } = visitorCountry ? await client.rpc('get_country_appearance', { p_country: visitorCountry }) : await client.rpc('get_appearance');
    if (error) return failed(error);
    const rows = z.array(AppearanceRowSchema).safeParse(data);
    if (!rows.success) return unexpected();
    const first = rows.data[0];
    return ok(first ? parsePalette(toPaletteInput(first)) : null);
  },
  /** The language of this user's territory's Country, or null when the territory has no Country. */
  async countryLanguage(): Promise<ApiResult<string | null>> {
    const { data, error } = await client.rpc('my_default_language');
    if (error) return failed(error);
    return data === null || isLanguageCode(data) ? ok(data) : unexpected();
  },
  /** The languages the apps offer this person: their Country's languages in the Master's order, or every active language when they have no Country. */
  async myLanguages(): Promise<ApiResult<LanguageOption[]>> {
    const { data, error } = await client.rpc('my_languages');
    if (error) return failed(error);
    const parsed = z.array(LanguageRowSchema).safeParse(data);
    return parsed.success ? ok(parsed.data.map(toLanguageOption)) : unexpected();
  },
  /** The currency, time zone, phone code, date format and distance unit of this person's Country (website: Admin, Country settings). */
  async countrySettings(visitorCountry: string | null = null): Promise<ApiResult<CountrySettings>> {
    const { data, error } = await client.rpc('my_country_settings', { p_country: visitorCountry });
    if (error) return failed(error);
    const parsed = parseCountrySettings(data);
    return parsed ? ok(parsed) : unexpected();
  },
  /** The text settings (size, weight, font) for this user: their white-label franchise's, otherwise the platform's. null when none are stored or they fail the checks. */
  async typography(): Promise<ApiResult<Typography | null>> {
    const { data, error } = await client.rpc('get_typography');
    if (error) return failed(error);
    const rows = z.array(TypographyRowSchema).safeParse(data);
    if (!rows.success) return unexpected();
    const first = rows.data[0];
    return ok(first ? parseTypography(toTypographyInput(first)) : null);
  },
  /** Corners, shadow, spacing, icons and the buttons on Home for this user: their white-label franchise's, else their Country's, else the platform's. */
  async look(visitorCountry: string | null = null): Promise<ApiResult<Look | null>> {
    const { data, error } = await client.rpc('get_app_look', { p_country: visitorCountry });
    if (error) return failed(error);
    const rows = z.array(LookRowSchema).safeParse(data);
    if (!rows.success) return unexpected();
    const first = rows.data[0];
    return ok(first ? parseLook(toLookInput(first)) : null);
  },
  /** The Countries a customer can pick (the Country button on Home), in the language of the app. */
  async countries(language: string): Promise<ApiResult<CountryOption[]>> {
    const { data, error } = await client.rpc('app_countries');
    if (error) return failed(error);
    const rows = z.array(CountryOptionRowSchema).safeParse(data);
    if (!rows.success) return unexpected();
    // Names in other languages are written by the Master; until they load, or when a Country has none, the English name shows.
    const names = language === 'en' ? null : z.array(CountryNameRowSchema).safeParse((await client.rpc('my_country_names', { p_language: language })).data);
    const byId = new Map(names?.success ? names.data.filter((n) => n.field === 'name').map((n) => [n.entity_id, n.text_value]) : []);
    return ok(rows.data.map((r) => toCountryOption(r, byId.get(r.id))));
  },
  /** Moves the signed-in customer to a Country. `blocked`: an open order or request must be finished first. */
  async pickCountry(id: string): Promise<ApiResult<{ changed: boolean; blocked: boolean }>> {
    const { data, error } = await client.rpc('set_my_country', { p_country: id });
    if (error) return failed(error);
    const parsed = z.object({ changed: z.boolean(), blocked: z.boolean() }).safeParse(data);
    return parsed.success ? ok(parsed.data) : unexpected();
  },
  /** The address of a picture an admin uploaded for the look (Appearance, Pictures and icons). */
  lookPictureUrl(path: string): string {
    return client.storage.from('look-pictures').getPublicUrl(path).data.publicUrl;
  },
  /** Every home-screen widget with on/off and order, for this user's franchise (or the platform). */
  async homeWidgets(app: HomeApp): Promise<ApiResult<WidgetSetting[]>> {
    const { data, error } = await client.rpc('get_home_widgets', { p_app: app });
    if (error) return failed(error);
    const rows = z.array(WidgetRowSchema).safeParse(data);
    return rows.success ? ok(rows.data.map(toWidgetSetting)) : unexpected();
  },
});
export type AppearanceApi = ReturnType<typeof createAppearanceApi>;

/** For ThemeProvider: waits for the saved sign-in to load (so a white-label user gets their franchise's colours), then asks the server. */
export const paletteLoader = (client: SupabaseClient) => async (): Promise<Palette | null> => {
  await client.auth.getSession();
  const r = await createAppearanceApi(client).palette();
  return r.ok ? r.data : null;
};

/** For CountrySettingsProvider: waits for the saved sign-in, then asks the server for the person's Country. */
export const countrySettingsLoader = (client: SupabaseClient, visitorCountry: string | null = null) => async (): Promise<CountrySettings | null> => {
  await client.auth.getSession();
  const r = await createAppearanceApi(client).countrySettings(visitorCountry);
  return r.ok ? r.data : null;
};

/** For ThemeProvider: the same, for the text settings. */
export const typographyLoader = (client: SupabaseClient) => async (): Promise<Typography | null> => {
  await client.auth.getSession();
  const r = await createAppearanceApi(client).typography();
  return r.ok ? r.data : null;
};

/** For ThemeProvider: the same, for corners, shadow, spacing and icons. */
export const lookLoader = (client: SupabaseClient) => async (): Promise<Look | null> => {
  await client.auth.getSession();
  const r = await createAppearanceApi(client).look();
  return r.ok ? r.data : null;
};
