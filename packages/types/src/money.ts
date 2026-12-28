import { activeCurrency } from './countrySettings';

/** ISO 4217: how many decimals the minor unit of a currency has. Most have two. Written by hand so it behaves the same on every phone. */
const NO_DECIMALS = new Set(['BIF', 'CLP', 'DJF', 'GNF', 'ISK', 'JPY', 'KMF', 'KRW', 'PYG', 'RWF', 'UGX', 'UYI', 'VND', 'VUV', 'XAF', 'XOF', 'XPF']);
const THREE_DECIMALS = new Set(['BHD', 'IQD', 'JOD', 'KWD', 'LYD', 'OMR', 'TND']);
export const currencyDigits = (currency: string): number => (NO_DECIMALS.has(currency) ? 0 : THREE_DECIMALS.has(currency) ? 3 : 2);
/** The decimals of the given currency, or of the person's Country when none is given (two while the settings are not loaded). */
export const digitsFor = (currency?: string | null): number => { const code = currency ?? activeCurrency(); return code === null ? 2 : currencyDigits(code); };
/** The currency code for a field label, empty while the settings are not loaded. */
export const currencyLabel = (): string => activeCurrency() ?? '';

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
