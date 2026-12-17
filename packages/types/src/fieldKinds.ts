import { translate, type TranslationKey } from '@lelelolo/i18n';
import { digitsFor, parseMoney } from './money';

/** What a form field holds. The kind decides the keyboard, the autofill, how typing is cleaned and what is checked when the person leaves the field. */
export type FieldKind = 'text' | 'money' | 'integer' | 'percent' | 'phone' | 'email' | 'name' | 'url' | 'code' | 'password';

/** How a phone or browser should treat a field. Plain strings that match React Native's and the DOM's own words. */
export type FieldPreset = {
  keyboard: 'default' | 'decimal-pad' | 'number-pad' | 'phone-pad' | 'email-address' | 'url';
  inputMode: 'text' | 'decimal' | 'numeric' | 'tel' | 'email' | 'url';
  inputType: 'text' | 'tel' | 'email' | 'url' | 'password';
  autoComplete: 'off' | 'name' | 'email' | 'tel' | 'password';
  textContentType: 'none' | 'name' | 'emailAddress' | 'telephoneNumber' | 'URL' | 'password';
  autoCapitalize: 'none' | 'words' | 'characters' | 'sentences';
  autoCorrect: boolean;
  secure: boolean;
  /** Longest text the field takes when the screen gives no limit of its own. */
  maxLength: number | null;
};

const BASE: FieldPreset = { keyboard: 'default', inputMode: 'text', inputType: 'text', autoComplete: 'off', textContentType: 'none', autoCapitalize: 'sentences', autoCorrect: true, secure: false, maxLength: null };
const PRESETS: Record<FieldKind, FieldPreset> = {
  text: BASE,
  money: { ...BASE, keyboard: 'decimal-pad', inputMode: 'decimal', autoCapitalize: 'none', autoCorrect: false, maxLength: 14 },
  integer: { ...BASE, keyboard: 'number-pad', inputMode: 'numeric', autoCapitalize: 'none', autoCorrect: false, maxLength: 20 },
  percent: { ...BASE, keyboard: 'decimal-pad', inputMode: 'decimal', autoCapitalize: 'none', autoCorrect: false, maxLength: 6 },
  phone: { ...BASE, keyboard: 'phone-pad', inputMode: 'tel', inputType: 'tel', autoComplete: 'tel', textContentType: 'telephoneNumber', autoCapitalize: 'none', autoCorrect: false, maxLength: 20 },
  email: { ...BASE, keyboard: 'email-address', inputMode: 'email', inputType: 'email', autoComplete: 'email', textContentType: 'emailAddress', autoCapitalize: 'none', autoCorrect: false, maxLength: 254 },
  name: { ...BASE, autoComplete: 'name', textContentType: 'name', autoCapitalize: 'words', maxLength: 80 },
  url: { ...BASE, keyboard: 'url', inputMode: 'url', inputType: 'url', textContentType: 'URL', autoCapitalize: 'none', autoCorrect: false, maxLength: 300 },
  code: { ...BASE, autoCapitalize: 'characters', autoCorrect: false, maxLength: 32 },
  password: { ...BASE, inputType: 'password', autoComplete: 'password', textContentType: 'password', autoCapitalize: 'none', autoCorrect: false, secure: true, maxLength: 128 },
};
export const fieldPreset = (kind: FieldKind): FieldPreset => PRESETS[kind];

const keepDecimals = (text: string, decimals: number): string => {
  const cut = text.indexOf('.');
  if (cut < 0) return text;
  if (decimals === 0) return text.slice(0, cut);
  return `${text.slice(0, cut)}.${text.slice(cut + 1).replace(/\./g, '').slice(0, decimals)}`;
};

/** Typing: removes what can never be valid for the kind. It never rejects a half-typed value ("12." stays). `currency` sets the decimals of a money field. */
export const cleanField = (kind: FieldKind, text: string, currency?: string | null): string => {
  switch (kind) {
    case 'money': return keepDecimals(text.replace(/[^0-9.,]/g, ''), digitsFor(currency));
    case 'integer': return text.replace(/\D/g, '');
    case 'percent': return keepDecimals(text.replace(/[^0-9.]/g, ''), 2);
    case 'phone': return text.replace(/[^0-9+\-() ]/g, '');
    case 'email': case 'url': return text.replace(/\s/g, '');
    case 'name': return text.replace(/^\s+/, '').replace(/\s{2,}/g, ' ');
    case 'code': return text.replace(/[^A-Za-z0-9_-]/g, '').toUpperCase();
    default: return text;
  }
};

/** Leaving the field: trims, and makes an email lower case. */
export const finishField = (kind: FieldKind, text: string): string => {
  if (kind === 'password') return text;
  const trimmed = text.trim();
  if (kind === 'email') return trimmed.toLowerCase();
  if (kind === 'money' || kind === 'percent') return trimmed.replace(/\.$/, '');
  return trimmed;
};

/** The words for a problem, in the person's language. Null when the field is empty (a missing value is the form's own message) or fine. */
export const fieldProblem = (kind: FieldKind, text: string, currency?: string | null): string | null => {
  const value = text.trim();
  if (value === '') return null;
  const bad = (key: TranslationKey): string => translate(key);
  switch (kind) {
    case 'money': return parseMoney(value, currency) === null ? bad('field.err.money') : null;
    case 'integer': return /^\d+$/.test(value) ? null : bad('field.err.integer');
    case 'percent': { const n = Number(value); return /^\d+(\.\d{1,2})?$/.test(value) && n <= 100 ? null : bad('field.err.percent'); }
    case 'phone': { const digits = value.replace(/\D/g, '').length; return digits >= 7 && digits <= 15 && /^\+?[0-9 ()-]+$/.test(value) ? null : bad('field.err.phone'); }
    case 'email': return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value) ? null : bad('field.err.email');
    case 'url': return /^https?:\/\/[^\s/]+\.[^\s/]{2,}(\/\S*)?$/i.test(value) ? null : bad('field.err.url');
    default: return null;
  }
};
