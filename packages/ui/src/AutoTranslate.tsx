import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { Text, type TextProps } from 'react-native';
import { useLanguage, type KeyValueStorage } from '@lelelolo/i18n';
import { needsTranslation, TRANSLATE_LIMITS, type TranslateTarget } from '@lelelolo/types';

/** Translates a list of texts into `target`: one entry per text, null where the service could not. Fails when translation is not set up. */
export type TranslateFn = (texts: readonly string[], target: TranslateTarget) => Promise<{ ok: true; data: (string | null)[] } | { ok: false }>;

type Value = { available: boolean; enabled: boolean; setEnabled: (on: boolean) => void; lookup: (text: string) => string | null; request: (text: string) => void };
const OFF: Value = { available: false, enabled: false, setEnabled: () => undefined, lookup: () => null, request: () => undefined };
const Context = createContext<Value>(OFF);

export const AUTO_TRANSLATE_KEY = 'lelelolo.autoTranslate';
const BATCH_WAIT_MS = 60;

/**
 * Grab's "AI Translate": text that vendors typed is shown in the app language. On by default, the person can switch it off on the Language page.
 * Pass `translate` null (no connection, or a screen without customers) and the feature is not available: nothing is requested and the switch is hidden.
 * Texts are asked for in small batches. If the service fails once, it is not asked again until the app restarts, and the original text stays.
 */
export const AutoTranslateProvider = ({ translate, storage, children }: { translate: TranslateFn | null; storage: KeyValueStorage; children: ReactNode }) => {
  const { language: locale } = useLanguage();
  const [enabled, setEnabledState] = useState(true);
  const [version, setVersion] = useState(0);
  const done = useRef(new Map<string, string>());
  const queued = useRef(new Set<string>());
  const asked = useRef(new Set<string>());
  const broken = useRef(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    let cancelled = false;
    storage.getItem(AUTO_TRANSLATE_KEY).then((v) => { if (!cancelled && v === '0') setEnabledState(false); }).catch(() => undefined);
    return () => { cancelled = true; };
  }, [storage]);

  const setEnabled = useCallback((on: boolean) => { setEnabledState(on); void storage.setItem(AUTO_TRANSLATE_KEY, on ? '1' : '0').catch(() => undefined); }, [storage]);

  const flush = useCallback(async () => {
    timer.current = null;
    if (!translate || broken.current) return;
    const batch = [...queued.current].slice(0, TRANSLATE_LIMITS.maxTexts);
    batch.forEach((k) => queued.current.delete(k));
    if (batch.length === 0) return;
    const target: TranslateTarget = batch[0]!.slice(0, batch[0]!.indexOf('|'));
    const texts = batch.map((k) => k.slice(k.indexOf('|') + 1));
    const result = await translate(texts, target).catch(() => ({ ok: false as const }));
    if (!result.ok) { broken.current = true; return; }
    result.data.forEach((t, i) => { if (t) done.current.set(batch[i]!, t); });
    setVersion((v) => v + 1);
    if (queued.current.size > 0 && !timer.current) timer.current = setTimeout(() => { void flush(); }, BATCH_WAIT_MS);
  }, [translate]);

  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);

  const value = useMemo<Value>(() => {
    const key = (text: string) => `${locale}|${text}`;
    return {
      available: translate !== null,
      enabled,
      setEnabled,
      lookup: (text) => done.current.get(key(text)) ?? null,
      request: (text) => {
        const k = key(text);
        if (!translate || !enabled || broken.current || done.current.has(k) || asked.current.has(k) || !needsTranslation(text, locale)) return;
        asked.current.add(k);
        queued.current.add(k);
        if (!timer.current) timer.current = setTimeout(() => { void flush(); }, BATCH_WAIT_MS);
      },
    };
    // `version` makes the value change when new translations arrive, so the texts below show them.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [translate, enabled, setEnabled, locale, flush, version]);

  return <Context.Provider value={value}>{children}</Context.Provider>;
};

/** For the Language page: is the feature there, and is it on. */
export const useAutoTranslateSetting = (): { available: boolean; enabled: boolean; setEnabled: (on: boolean) => void } => {
  const { available, enabled, setEnabled } = useContext(Context);
  return { available, enabled, setEnabled };
};

/** The text in the app language when it has been translated, otherwise as the vendor typed it. */
export const useAutoTranslated = (text: string): string => {
  const { enabled, lookup, request } = useContext(Context);
  useEffect(() => { request(text); }, [request, text]);
  return enabled ? lookup(text) ?? text : text;
};

/** A Text for vendor-typed words (shop name, service title). Use it instead of Text for those. */
export const TranslatedText = ({ text, ...rest }: Omit<TextProps, 'children'> & { text: string }) => <Text {...rest}>{useAutoTranslated(text)}</Text>;
