import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { parsePalette, parseTypography, type Palette, type Typography } from '@lelelolo/tokens';
import { LanguageRowSchema, toLanguageOption, type LanguageOption, parseCountrySettings, type CountrySettings, AppearanceRowSchema, toPaletteInput, toTypographyInput, toWidgetSetting, TypographyRowSchema, WidgetRowSchema, type HomeApp, type WidgetSetting } from '@lelelolo/types';
import { isLanguageCode } from '@lelelolo/i18n';
import { failed, ok, unexpected, type ApiResult } from './result';

export const createAppearanceApi = (client: SupabaseClient) => ({
  /** The colours for this user: their white-label franchise's, otherwise the platform's. null when none are stored or they fail the checks. */
  async palette(): Promise<ApiResult<Palette | null>> {
    const { data, error } = await client.rpc('get_appearance');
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
  async countrySettings(): Promise<ApiResult<CountrySettings>> {
    const { data, error } = await client.rpc('my_country_settings');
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
export const countrySettingsLoader = (client: SupabaseClient) => async (): Promise<CountrySettings | null> => {
  await client.auth.getSession();
  const r = await createAppearanceApi(client).countrySettings();
  return r.ok ? r.data : null;
};

/** For ThemeProvider: the same, for the text settings. */
export const typographyLoader = (client: SupabaseClient) => async (): Promise<Typography | null> => {
  await client.auth.getSession();
  const r = await createAppearanceApi(client).typography();
  return r.ok ? r.data : null;
};
