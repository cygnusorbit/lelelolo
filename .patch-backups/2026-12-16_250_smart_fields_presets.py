"""Patch 250 (smart fields, phase 1): shared presets. A field names its kind (money, integer, percent, phone, email, name, url, code, password); the kind sets the keyboard, autofill, live clean-up and the check on blur. No existing field changes yet (phase 2 rolls them out)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("250_smart_fields_presets")

p.create("packages/types/src/fieldKinds.ts", r"""import { translate, type TranslationKey } from '@lelelolo/i18n';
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
  integer: { ...BASE, keyboard: 'number-pad', inputMode: 'numeric', autoCapitalize: 'none', autoCorrect: false, maxLength: 9 },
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
""")
p.replace_once("packages/types/src/index.ts", "export * from './money';", "export * from './money';\nexport * from './fieldKinds';")

en = "packages/i18n/src/messages/en.ts"
p.replace_once(en, "  'unit.miles': '{{n}} mi',", """  'unit.miles': '{{n}} mi',
  'field.err.money': 'Enter an amount, for example 350 or 350.50',
  'field.err.integer': 'Enter a whole number',
  'field.err.percent': 'Enter a percent from 0 to 100',
  'field.err.phone': 'Enter a phone number with 7 to 15 digits',
  'field.err.email': 'Enter an email address like name@example.com',
  'field.err.url': 'Enter a web address starting with https://',""")
th = "packages/i18n/src/messages/th.ts"
p.replace_once(th, "  'unit.miles': '{{n}} ไมล์',", """  'unit.miles': '{{n}} ไมล์',
  'field.err.money': 'กรอกจำนวนเงิน เช่น 350 หรือ 350.50',
  'field.err.integer': 'กรอกจำนวนเต็ม',
  'field.err.percent': 'กรอกเปอร์เซ็นต์ตั้งแต่ 0 ถึง 100',
  'field.err.phone': 'กรอกเบอร์โทร 7 ถึง 15 หลัก',
  'field.err.email': 'กรอกอีเมล เช่น name@example.com',
  'field.err.url': 'กรอกเว็บไซต์ที่ขึ้นต้นด้วย https://',""")

# ---- app TextField ----
T = "packages/ui/src/TextField.tsx"
p.replace_once(T, "import { Text, TextInput, View, type KeyboardTypeOptions } from 'react-native';\nimport { colors,", "import { useState } from 'react';\nimport { Text, TextInput, View, type KeyboardTypeOptions } from 'react-native';\nimport { cleanField, fieldPreset, fieldProblem, finishField, type FieldKind } from '@lelelolo/types';\nimport { colors,")
p.replace_once(T, "  multiline?: boolean;\n};", """  multiline?: boolean;
  /** What the field holds: sets the keyboard, autofill, clean-up while typing and a check when the person leaves it. */
  kind?: FieldKind;
  /** The currency of a money field (the Country's when not given). */
  currency?: string;
};""")
p.replace_once(T, "export const TextField = ({ label, value, onChangeText, error, keyboardType, placeholder, maxLength, multiline = false }: TextFieldProps) => (\n  <View style={{ gap: spacing.xs }}>",
"""export const TextField = ({ label, value, onChangeText, error, keyboardType, placeholder, maxLength, multiline = false, kind = 'text', currency }: TextFieldProps) => {
  const preset = fieldPreset(kind);
  const [left, setLeft] = useState(false);
  const problem = error ?? (left ? fieldProblem(kind, value, currency) : null);
  return (
  <View style={{ gap: spacing.xs }}>""")
p.replace_once(T, "      onChangeText={onChangeText}\n      keyboardType={keyboardType}\n      placeholder={placeholder}", """      onChangeText={(t) => onChangeText(cleanField(kind, t, currency))}
      onBlur={() => { setLeft(true); const done = finishField(kind, value); if (done !== value) onChangeText(done); }}
      keyboardType={keyboardType ?? (preset.keyboard as KeyboardTypeOptions)}
      autoCapitalize={preset.autoCapitalize}
      autoCorrect={preset.autoCorrect}
      autoComplete={preset.autoComplete}
      textContentType={preset.textContentType}
      secureTextEntry={preset.secure}
      placeholder={placeholder}""")
p.replace_once(T, "      maxLength={maxLength}\n      multiline", "      maxLength={maxLength ?? preset.maxLength ?? undefined}\n      multiline")
p.replace_once(T, "borderColor: error ? colors.danger", "borderColor: problem ? colors.danger")
p.replace_once(T, "    {error ? <Text style={{ ...nativeText.caption, color: colors.danger }}>{error}</Text> : null}\n  </View>\n);", "    {problem ? <Text style={{ ...nativeText.caption, color: colors.danger }}>{problem}</Text> : null}\n  </View>\n  );\n};")

# ---- web Field ----
W = "apps/web/src/components/ui.tsx"
p.replace_once(W, "import { colors, minHitArea, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';", "import { colors, minHitArea, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';\nimport { cleanField, fieldPreset, fieldProblem, finishField, type FieldKind } from '@lelelolo/types';")
old_start = "export const Field = ({ label, value, onChange, placeholder, type = 'text', inputMode, maxLength }:"
cur = p._current(__import__('pathlib').Path(os.environ.get('LELELOLO_ROOT', '.')) / W)
i = cur.index(old_start); j = cur.index("\n);\n", i) + 4
block = cur[i:j]
sig_end = block.index("}) => (")
sig = block[:sig_end]
new_block = sig.replace("maxLength }:", "maxLength, kind = 'text', currency }:").replace("maxLength?: number", "maxLength?: number; kind?: FieldKind; currency?: string") + """}) => {
  const preset = fieldPreset(kind);
  const [left, setLeft] = useState(false);
  const problem = fieldProblem(kind, value, currency);
  return (
    <label style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs, flex: 1, minWidth: 160 }}>
      <span style={{ ...textStyles.h3, color: themeVar.text }}>{label}</span>
      <input
        style={{ ...inputStyle, ...(left && problem ? { borderColor: colors.danger } : {}) }} value={value} type={kind === 'text' || kind === 'money' || kind === 'integer' || kind === 'percent' || kind === 'code' || kind === 'name' ? type : preset.inputType}
        inputMode={inputMode ?? (kind === 'text' ? undefined : (preset.inputMode as 'text' | 'numeric' | 'decimal' | 'tel'))} maxLength={maxLength ?? preset.maxLength ?? undefined} placeholder={placeholder}
        autoComplete={preset.autoComplete === 'password' ? 'current-password' : preset.autoComplete} autoCapitalize={preset.autoCapitalize} spellCheck={preset.autoCorrect}
        onChange={(e) => onChange(cleanField(kind, e.target.value, currency))} onBlur={() => { setLeft(true); const done = finishField(kind, value); if (done !== value) onChange(done); }}
        aria-invalid={left && problem ? true : undefined}
      />
      {left && problem ? <span style={{ ...textStyles.caption, color: colors.danger }}>{problem}</span> : null}
    </label>
  );
};
"""
p.replace_once(W, block, new_block)

# ---- tests ----
p.create("packages/types/src/fieldKinds.test.ts", r"""import { afterEach, describe, expect, it } from 'vitest';
import { cleanField, fieldPreset, fieldProblem, finishField, setCountrySettings } from './index';

afterEach(() => setCountrySettings(null));

describe('field presets', () => {
  it('give each kind its keyboard and autofill', () => {
    expect(fieldPreset('money')).toMatchObject({ keyboard: 'decimal-pad', inputMode: 'decimal', autoCorrect: false });
    expect(fieldPreset('phone')).toMatchObject({ keyboard: 'phone-pad', inputType: 'tel', autoComplete: 'tel' });
    expect(fieldPreset('email')).toMatchObject({ keyboard: 'email-address', autoCapitalize: 'none', autoComplete: 'email' });
    expect(fieldPreset('name')).toMatchObject({ autoCapitalize: 'words', autoComplete: 'name' });
    expect(fieldPreset('password')).toMatchObject({ secure: true, inputType: 'password' });
    expect(fieldPreset('text').maxLength).toBeNull();
  });
});

describe('cleaning while typing', () => {
  it('keeps only what an amount can hold, with the decimals of the currency', () => {
    expect(cleanField('money', 'ab1,2x00.555', 'THB')).toBe('1,200.55');
    expect(cleanField('money', '1200.5', 'JPY')).toBe('1200');
    expect(cleanField('money', '12.', 'USD')).toBe('12.');
    expect(cleanField('money', '1.2.3', 'USD')).toBe('1.23');
    expect(cleanField('money', '1.2345', 'KWD')).toBe('1.234');
  });
  it('cleans the other kinds', () => {
    expect(cleanField('integer', '12a3.4')).toBe('1234');
    expect(cleanField('percent', '12.345%')).toBe('12.34');
    expect(cleanField('phone', '+66 (81) 234-5678 ext')).toBe('+66 (81) 234-5678 ');
    expect(cleanField('email', ' a b@x.com ')).toBe('ab@x.com');
    expect(cleanField('name', '  Mali   Chai')).toBe('Mali Chai');
    expect(cleanField('code', 'ab 12-x!')).toBe('AB12-X');
    expect(cleanField('text', '  keep  me ')).toBe('  keep  me ');
    expect(cleanField('password', ' a b ')).toBe(' a b ');
  });
});

describe('leaving a field', () => {
  it('trims and lower-cases an email, drops a dangling point', () => {
    expect(finishField('email', '  Me@Example.COM ')).toBe('me@example.com');
    expect(finishField('money', '12. ')).toBe('12');
    expect(finishField('name', ' Mali ')).toBe('Mali');
    expect(finishField('password', ' x ')).toBe(' x ');
  });
  it('reports a problem only for a value that is there and wrong', () => {
    expect(fieldProblem('money', '', 'THB')).toBeNull();
    expect(fieldProblem('money', '350.50', 'THB')).toBeNull();
    expect(fieldProblem('money', '350.555', 'THB')).not.toBeNull();
    expect(fieldProblem('money', '5.5', 'JPY')).not.toBeNull();
    expect(fieldProblem('integer', '12')).toBeNull();
    expect(fieldProblem('percent', '100')).toBeNull();
    expect(fieldProblem('percent', '100.5')).not.toBeNull();
    expect(fieldProblem('phone', '+66 81 234 5678')).toBeNull();
    expect(fieldProblem('phone', '12345')).not.toBeNull();
    expect(fieldProblem('email', 'a@b.co')).toBeNull();
    expect(fieldProblem('email', 'a@b')).not.toBeNull();
    expect(fieldProblem('url', 'https://lelelolo.com/x')).toBeNull();
    expect(fieldProblem('url', 'lelelolo.com')).not.toBeNull();
    expect(fieldProblem('name', 'anything')).toBeNull();
  });
  it('uses the currency of the Country when none is given', () => {
    setCountrySettings({ code: 'JP', currency: 'JPY', language: 'en', timeZone: 'Asia/Tokyo', phoneCode: '+81', dateFormat: 'ymd', distanceUnit: 'km' });
    expect(fieldProblem('money', '500')).toBeNull();
    expect(fieldProblem('money', '500.5')).not.toBeNull();
    expect(cleanField('money', '500.5')).toBe('500');
  });
});
""")
p.apply()
