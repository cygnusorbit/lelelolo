'use client';
import { useEffect } from 'react';
import { DEFAULT_WEB_THEME, parseWebColours, parseWebTheme } from '@lelelolo/tokens';
import { getClient } from './supabase';
import { WEB_COLOURS_STORAGE_KEY, applyWebTheme, forgetStoredWebColours } from './webTheme';

/** Whose saved look is already in place in this tab, so moving between pages does not ask the database again. */
let syncedFor: string | null = null;

/** What get_web_look() answers: null when the person never saved anything. */
export type SavedLook = { theme?: unknown; colours?: unknown } | null;

/** Puts a saved look in place and in this browser's copy (the default theme and no colour changes when nothing is saved). */
export const applySavedLook = (data: unknown): void => {
  const look = (typeof data === 'object' && data !== null ? data : null) as SavedLook;
  const theme = parseWebTheme(look?.theme) ?? DEFAULT_WEB_THEME;
  const map = parseWebColours(look?.colours);
  if (!look) forgetStoredWebColours();
  applyWebTheme(theme, true, look ? map[theme] ?? {} : undefined);
  if (look) { try { window.localStorage.setItem(WEB_COLOURS_STORAGE_KEY, JSON.stringify(map)); } catch { /* storage blocked */ } }
};

/**
 * Puts the signed-in person's saved look (theme and colours) in place, so it follows them to any browser.
 * Never saved: the default, so the previous person's choice on a shared computer does not carry over.
 * If the database cannot be asked (offline, migration missing), the browser copy stays as it is.
 */
export const useSyncWebTheme = (userId: string | null): void => {
  useEffect(() => {
    if (!userId || syncedFor === userId) return undefined;
    const client = getClient();
    if (!client) return undefined;
    let alive = true;
    void client.rpc('get_web_look').then(({ data, error }) => {
      if (!alive || error) return;
      syncedFor = userId;
      applySavedLook(data);
    });
    return () => { alive = false; };
  }, [userId]);
};

/** After a save or reset on the Theme page: what is now in place is the saved look. */
export const markWebThemeSynced = (userId: string | null): void => { syncedFor = userId; };
