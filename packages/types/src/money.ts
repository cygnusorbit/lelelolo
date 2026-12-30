import { z } from 'zod';
import { activeCurrency } from './countrySettings';

/** ISO 4217: how many decimals the minor unit of a currency has. Most have two. Written by hand so it behaves the same on every phone. */
const NO_DECIMALS = new Set(['BIF', 'CLP', 'DJF', 'GNF', 'ISK', 'JPY', 'KMF', 'KRW', 'PYG', 'RWF', 'UGX', 'UYI', 'VND', 'VUV', 'XAF', 'XOF', 'XPF']);
const THREE_DECIMALS = new Set(['BHD', 'IQD', 'JOD', 'KWD', 'LYD', 'OMR', 'TND']);
export const currencyDigits = (currency: string): number => (NO_DECIMALS.has(currency) ? 0 : THREE_DECIMALS.has(currency) ? 3 : 2);
/** The decimals of the given currency, or of the person's Country when none is given (two while the settings are not loaded). */
export const digitsFor = (currency?: string | null): number => { const code = currency ?? activeCurrency(); return code === null ? 2 : currencyDigits(code); };
/** The currency code for a field label: the given one (a shop's or an order's), else the Country's; empty while the settings are not loaded. */
export const currencyLabel = (currency?: string | null): string => currency ?? activeCurrency() ?? '';

const symbols = new Map<string, string>();
/** The short sign of a currency (฿, $, ¥), or its code when the phone does not know one. */
export const currencySymbol = (currency: string): string => {
  const known = symbols.get(currency);
  if (known !== undefined) return known;
  let symbol = currency;
  if (typeof Intl !== 'undefined' && typeof Intl.NumberFormat === 'function') {
    // format(0) exists on every phone; NumberFormat.formatToParts does not (Hermes). Drop the digits, separators and spaces and what is left is the sign.
    const sign = new Intl.NumberFormat('en', { style: 'currency', currency, currencyDisplay: 'narrowSymbol' }).format(0).replace(/[\d\s.,\u00a0\u202f]/g, '');
    if (sign !== '') symbol = sign;
  }
  symbols.set(currency, symbol);
  return symbol;
};

const numberText = (abs: number, digits: number): string => {
  const unit = 10 ** digits;
  const whole = Math.floor(abs / unit).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  const rest = abs % unit;
  return `${whole}${rest === 0 ? '' : `.${String(rest).padStart(digits, '0')}`}`;
};

/** An amount in minor units with its currency sign: whole units without decimals, otherwise all decimals. Without a currency (settings not loaded) just the number. */
export const formatMoney = (minor: number, currency?: string | null): string => {
  const code = currency ?? activeCurrency();
  const sign = minor < 0 ? '-' : '';
  const text = numberText(Math.abs(minor), code === null ? 2 : currencyDigits(code));
  if (code === null) return `${sign}${text}`;
  const symbol = currencySymbol(code);
  return `${sign}${symbol}${/^[A-Za-z]+$/.test(symbol) ? ' ' : ''}${text}`;
};

/** An amount without a sign, for a field a person edits ("350", "1,200.50"). */
export const minorToMajor = (minor: number, currency?: string | null): string => `${minor < 0 ? '-' : ''}${numberText(Math.abs(minor), digitsFor(currency))}`;
/** The same, without thousands commas and always with every decimal, for a file ("1200.50"). */
export const minorToPlain = (minor: number, currency?: string | null): string => (minor / 10 ** digitsFor(currency)).toFixed(digitsFor(currency));
/** Whole units (300) to minor units (30000 for two decimals). */
export const majorToMinor = (major: number, currency?: string | null): number => Math.round(major * 10 ** digitsFor(currency));

/** Parses an amount typed by a person ("350", "350.5", "1,200.00", "฿99") into minor units without float errors; null when it is not an amount of this currency. */
export const parseMoney = (input: string, currency?: string | null): number | null => {
  const code = currency ?? activeCurrency();
  const digits = digitsFor(code);
  let cleaned = input.replace(/[,\s]/g, '');
  if (code !== null) for (const mark of [currencySymbol(code), code]) if (mark !== '' && cleaned.startsWith(mark)) cleaned = cleaned.slice(mark.length);
  const m = (digits === 0 ? /^(\d+)$/ : new RegExp(`^(\\d+)(?:\\.(\\d{1,${digits}}))?$`)).exec(cleaned);
  if (!m) return null;
  const minor = Number(m[1]) * 10 ** digits + (digits === 0 ? 0 : Number((m[2] ?? '').padEnd(digits, '0')));
  return Number.isSafeInteger(minor) ? minor : null;
};

/** One total per currency, as the database sends it. Amounts in different currencies are never added together. */
export const MoneyTotalsSchema = z.array(z.object({ currency: z.string().length(3), amount_minor: z.number().int() }));
export type MoneyTotals = z.infer<typeof MoneyTotalsSchema>;
/** "฿1,200 · $35"; zero in the given currency when there is nothing yet. */
export const formatTotals = (totals: MoneyTotals, currency?: string | null): string =>
  totals.length === 0 ? formatMoney(0, currency) : totals.map((t) => formatMoney(t.amount_minor, t.currency)).join(' · ');

/** "USD ($)", or just the code when the sign is the code itself. */
export const currencyName = (currency: string): string => { const sign = currencySymbol(currency); return sign === currency ? currency : `${currency} (${sign})`; };

/** The Master's exchange rates: how much of each currency one US dollar is worth. */
export type ExchangeRates = ReadonlyMap<string, number>;
export const ExchangeRateRowSchema = z.object({ currency: z.string().length(3), per_usd: z.coerce.number().positive() });
/** An amount in another currency, only for comparing shops and the "about" hint, never for charging. Null when a rate is missing. Same sum as app.convert_minor. */
export const convertMinor = (minor: number, from: string, to: string, rates: ExchangeRates): number | null => {
  if (from === to) return minor;
  const a = rates.get(from); const b = rates.get(to);
  return a === undefined || b === undefined ? null : Math.round((minor / 10 ** currencyDigits(from) / a) * b * 10 ** currencyDigits(to));
};
