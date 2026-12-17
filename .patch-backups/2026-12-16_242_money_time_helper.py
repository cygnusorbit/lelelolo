"""Patch 242: one money and time reader. No code writes baht, a currency symbol or Asia/Bangkok any more; the Country's settings decide (plan: Release 1, Foundation)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch, ROOT
p = Patch("242_money_time_helper")

# ---------- 1. names without a currency in them ----------
RENAMES = [(r"\bformatBaht\b", "formatMoney"), (r"\bbahtToMinor\b", "parseMoney"), (r"\bminorToBaht\b", "minorToMajor"), (r"\bminTotalBaht\b", "minTotalMajor"),
           (r"\bPRICE_STEPS_BAHT\b", "PRICE_STEPS"), (r"\bsetPriceMaxBaht\b", "setPriceMaxMajor"), (r"\bpriceMaxBaht\b", "priceMaxMajor")]
SKIP = {"node_modules", ".next", "ios", "android", "dist", ".expo"}
for top in ("apps", "packages"):
    for dirpath, dirnames, filenames in os.walk(ROOT / top):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for fn in filenames:
            if not fn.endswith((".ts", ".tsx")):
                continue
            path = ROOT / dirpath / fn
            cur = p._current(path)
            new = cur
            for pat, to in RENAMES:
                new = re.sub(pat, to, new)
            if new != cur:
                p._set(path, new)

# ---------- 2. the settings store and the money helpers ----------
p.create("packages/types/src/countrySettings.ts", r"""import { z } from 'zod';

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
""")

p._set(ROOT / "packages/types/src/money.ts", r"""import { activeCurrency } from './countrySettings';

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
    const part = new Intl.NumberFormat('en', { style: 'currency', currency, currencyDisplay: 'narrowSymbol' }).formatToParts(0).find((x) => x.type === 'currency');
    if (part) symbol = part.value;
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
""")
p.replace_once("packages/types/src/index.ts", "export * from './money';", "export * from './money';\nexport * from './countrySettings';")
p._set(ROOT / "packages/vendor-core/src/money.ts", "/** Lives in @lelelolo/types so the customer and vendor apps share one parser. */\nexport { currencyLabel, formatMoney, majorToMinor, minorToMajor, parseMoney } from '@lelelolo/types';\n")

# ---------- 3. the old currency-bound formatter goes ----------
p.replace_once("packages/types/src/orderView.ts", r"""/** Whole baht without decimals, otherwise two decimals. Written by hand so it behaves the same on every phone. */
export const formatMoney = (minor: number): string => {
  const negative = minor < 0;
  const abs = Math.abs(minor);
  const whole = Math.floor(abs / 100).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  const cents = abs % 100;
  return `${negative ? '-' : ''}฿${whole}${cents === 0 ? '' : `.${String(cents).padStart(2, '0')}`}`;
};

""", "")
p.replace_once("packages/types/src/billing.ts", "import { formatMoney } from './orderView';", "import { activeCurrency } from './countrySettings';\nimport { currencyDigits, formatMoney } from './money';")
p.replace_once("packages/types/src/billing.ts", r"""/** "฿299" style for baht, "299.00 USD" for any other currency. The price is kept in minor units (satang, cents). */
export const formatPlanPrice = (minor: number, currency: string): string =>
  currency === 'THB' ? formatMoney(minor) : `${(minor / 100).toFixed(2)} ${currency}`;

/** "299" or "299.50" typed by the Master to minor units; null when it is not a positive amount with at most two decimals. */
export const parsePriceInput = (text: string): number | null => {
  const clean = text.trim().replace(',', '.');
  if (!/^\d{1,7}(\.\d{1,2})?$/.test(clean)) return null;
  const minor = Math.round(Number(clean) * 100);
  return minor > 0 ? minor : null;
};
export const priceInputText = (minor: number | null): string => (minor === null ? '' : (minor % 100 === 0 ? String(minor / 100) : (minor / 100).toFixed(2)));""",
r"""/** A plan price in its own currency ("฿299", "$9.99"): the sign and the decimals follow the currency. The price is kept in minor units. */
export const formatPlanPrice = (minor: number, currency: string): string => formatMoney(minor, currency);

const planDigits = (currency?: string | null): number => { const code = currency ?? activeCurrency(); return code === null ? 2 : currencyDigits(code); };
/** "299" or "299.50" typed by the Master to minor units; null when it is not a positive amount with no more decimals than the currency has. */
export const parsePriceInput = (text: string, currency?: string | null): number | null => {
  const digits = planDigits(currency);
  const clean = text.trim().replace(',', '.');
  if (!(digits === 0 ? /^\d{1,7}$/ : new RegExp(`^\\d{1,7}(\\.\\d{1,${digits}})?$`)).test(clean)) return null;
  const minor = Math.round(Number(clean) * 10 ** digits);
  return minor > 0 ? minor : null;
};
export const priceInputText = (minor: number | null, currency?: string | null): string => {
  if (minor === null) return '';
  const digits = planDigits(currency);
  const unit = 10 ** digits;
  return minor % unit === 0 ? String(minor / unit) : (minor / unit).toFixed(digits);
};""")

# ---------- 4. time zone: the Country's, never Bangkok in code ----------
p.replace_once("packages/types/src/booking.ts", "/** Same default as franchises.timezone in 0003. Used only when the database does not say. */\nexport const DEFAULT_TIME_ZONE = 'Asia/Bangkok';\n\n", "")
p.replace_once("packages/types/src/orderView.ts", "import { DEFAULT_TIME_ZONE, formatLocalDateTime, utcOffsetMinutes } from './booking';", "import { formatLocalDateTime, utcOffsetMinutes } from './booking';\nimport { activeTimeZone } from './countrySettings';")
p.replace_once("packages/types/src/orderView.ts", "timeZone: row.franchises?.timezone ?? DEFAULT_TIME_ZONE,", "timeZone: row.franchises?.timezone ?? activeTimeZone(),")
p.replace_once("packages/types/src/reviews.ts", "import { DEFAULT_TIME_ZONE, formatLocalDateTime, utcOffsetMinutes } from './booking';", "import { formatLocalDateTime, utcOffsetMinutes } from './booking';\nimport { activeTimeZone } from './countrySettings';")
p.replace_once("packages/types/src/reviews.ts", """/** "Fri 11 Dec, 10:00" in shop time (Bangkok for now). */
export const reviewDateText = (ms: number): string => formatLocalDateTime(ms, utcOffsetMinutes(DEFAULT_TIME_ZONE, ms));""",
"""/** "Fri 11 Dec, 10:00" in the given time zone, otherwise the person's territory's. */
export const reviewDateText = (ms: number, timeZone: string = activeTimeZone()): string => formatLocalDateTime(ms, utcOffsetMinutes(timeZone, ms));""")
p.replace_once("packages/types/src/platform.ts", "import { DEFAULT_TIME_ZONE, formatLocalDateTime, utcOffsetMinutes } from './booking';", "import { formatLocalDateTime, utcOffsetMinutes } from './booking';\nimport { activeTimeZone } from './countrySettings';")
p.replace_once("packages/types/src/platform.ts", "export const notificationTimeText = (ms: number): string => formatLocalDateTime(ms, utcOffsetMinutes(DEFAULT_TIME_ZONE, ms));",
 "export const notificationTimeText = (ms: number, timeZone: string = activeTimeZone()): string => formatLocalDateTime(ms, utcOffsetMinutes(timeZone, ms));")
p.replace_once("packages/supabase/src/orders.ts", "  DEFAULT_TIME_ZONE, ExtraRowSchema,", "  activeTimeZone, ExtraRowSchema,")
p.replace_once("packages/supabase/src/orders.ts", "timeZone: row.data.franchises?.timezone ?? DEFAULT_TIME_ZONE", "timeZone: row.data.franchises?.timezone ?? activeTimeZone()")

# ---------- 5. distance in the Country's unit ----------
p.replace_once("packages/types/src/tracking.ts", "import { translate } from '@lelelolo/i18n';\n", "import { translate } from '@lelelolo/i18n';\nimport { getCountrySettings } from './countrySettings';\n")
p.replace_once("packages/types/src/tracking.ts", """export const formatDistance = (meters: number): string =>
  meters < 1000 ? translate('unit.meters', { n: Math.max(10, Math.round(meters / 10) * 10) }) : translate('unit.km', { n: (meters / 1000).toFixed(1) });""",
"""export const formatDistance = (meters: number): string => {
  if (getCountrySettings()?.distanceUnit === 'mi') return translate('unit.miles', { n: Math.max(0.1, meters / 1609.344).toFixed(1) });
  return meters < 1000 ? translate('unit.meters', { n: Math.max(10, Math.round(meters / 10) * 10) }) : translate('unit.km', { n: (meters / 1000).toFixed(1) });
};""")

# ---------- 6. texts: no currency in a sentence, the currency is a parameter ----------
EN = "packages/i18n/src/messages/en.ts"
for old, new in [
  ("  'validation.priceBaht': 'Enter the price in baht',", "  'validation.price': 'Enter the price as a number',"),
  ("  'c.new.budgetFormat': 'Enter the budget in baht, for example 500',", "  'c.new.budgetFormat': 'Enter the budget as a number, for example 500',"),
  ("  'c.new.budget': 'Budget in baht (optional)',", "  'c.new.budget': 'Budget in {{currency}} (optional)',"),
  ("  'f.priceUpTo': 'Up to ฿{{n}}',", "  'f.priceUpTo': 'Up to {{amount}}',"),
  ("  'v.fromPrice': 'from ฿{{n}}',", "  'v.fromPrice': 'from {{amount}}',"),
  ("  'vd.amountFormat': 'Enter the amount in baht, for example 200',", "  'vd.amountFormat': 'Enter the amount as a number, for example 200',"),
  ("  'vd.amountBaht': 'Amount in baht',", "  'vd.amount': 'Amount in {{currency}}',"),
  ("  'vr.priceFormat': 'Enter your price in baht, for example 400',", "  'vr.priceFormat': 'Enter your price as a number, for example 400',"),
  ("  'vr.yourPrice': 'Your price in baht',", "  'vr.yourPrice': 'Your price in {{currency}}',"),
  ("  'vc.priceFormat': 'Enter the price in baht, for example 350',", "  'vc.priceFormat': 'Enter the price as a number, for example 350',"),
  ("  'vc.priceBaht': 'Price in baht',", "  'vc.price': 'Price in {{currency}}',"),
  ("  'shop.err.couponMin': 'The minimum order must be a whole number of baht',", "  'shop.err.couponMin': 'The minimum order must be a whole number',"),
  ("  'shop.coupons.amount': 'Baht off',", "  'shop.coupons.amount': 'Amount off ({{currency}})',"),
  ("  'shop.coupons.min': 'Minimum order (baht, optional)',", "  'shop.coupons.min': 'Minimum order ({{currency}}, optional)',"),
  ("  'shop.coupons.baht': '{{n}} baht off',", "  'shop.coupons.money': '{{amount}} off',"),
  ("  'unit.km': '{{n}} km',", "  'unit.km': '{{n}} km',\n  'unit.miles': '{{n}} mi',"),
]:
    p.replace_once(EN, old, new)
TH = "packages/i18n/src/messages/th.ts"
for old, new in [
  ("  'validation.priceBaht': 'กรอกราคาเป็นบาท',", "  'validation.price': 'กรอกราคาเป็นตัวเลข',"),
  ("  'c.new.budgetFormat': 'กรอกงบเป็นบาท เช่น 500',", "  'c.new.budgetFormat': 'กรอกงบเป็นตัวเลข เช่น 500',"),
  ("  'c.new.budget': 'งบเป็นบาท (ไม่บังคับ)',", "  'c.new.budget': 'งบเป็น {{currency}} (ไม่บังคับ)',"),
  ("  'f.priceUpTo': 'ไม่เกิน ฿{{n}}',", "  'f.priceUpTo': 'ไม่เกิน {{amount}}',"),
  ("  'v.fromPrice': 'เริ่มต้น ฿{{n}}',", "  'v.fromPrice': 'เริ่มต้น {{amount}}',"),
  ("  'vd.amountFormat': 'กรอกจำนวนเงินเป็นบาท เช่น 200',", "  'vd.amountFormat': 'กรอกจำนวนเงินเป็นตัวเลข เช่น 200',"),
  ("  'vd.amountBaht': 'จำนวนเงินเป็นบาท',", "  'vd.amount': 'จำนวนเงินเป็น {{currency}}',"),
  ("  'vr.priceFormat': 'กรอกราคาของคุณเป็นบาท เช่น 400',", "  'vr.priceFormat': 'กรอกราคาของคุณเป็นตัวเลข เช่น 400',"),
  ("  'vr.yourPrice': 'ราคาของคุณเป็นบาท',", "  'vr.yourPrice': 'ราคาของคุณเป็น {{currency}}',"),
  ("  'vc.priceFormat': 'กรอกราคาเป็นบาท เช่น 350',", "  'vc.priceFormat': 'กรอกราคาเป็นตัวเลข เช่น 350',"),
  ("  'vc.priceBaht': 'ราคาเป็นบาท',", "  'vc.price': 'ราคาเป็น {{currency}}',"),
  ("  'shop.err.couponMin': 'ยอดสั่งขั้นต่ำต้องเป็นจำนวนเต็มบาท',", "  'shop.err.couponMin': 'ยอดสั่งขั้นต่ำต้องเป็นจำนวนเต็ม',"),
  ("  'shop.coupons.amount': 'ลดเป็นบาท',", "  'shop.coupons.amount': 'ลดเป็นจำนวนเงิน ({{currency}})',"),
  ("  'shop.coupons.min': 'ยอดสั่งขั้นต่ำ (บาท ถ้ามี)',", "  'shop.coupons.min': 'ยอดสั่งขั้นต่ำ ({{currency}} ถ้ามี)',"),
  ("  'shop.coupons.baht': 'ลด {{n}} บาท',", "  'shop.coupons.money': 'ลด {{amount}}',"),
  ("  'unit.km': '{{n}} กม.',", "  'unit.km': '{{n}} กม.',\n  'unit.miles': '{{n}} ไมล์',"),
]:
    p.replace_once(TH, old, new)
p.replace_once("packages/types/src/request.ts", "z.number().int('validation.priceBaht').min(0, 'validation.priceBaht')", "z.number().int('validation.price').min(0, 'validation.price')")

# ---------- 7. screens: labels take the currency, amounts use the one formatter ----------
p.replace_once("apps/vendor/app/catalog.tsx", "import { parseMoney, minorToMajor, OfferDraftSchema } from '@lelelolo/vendor-core';", "import { currencyLabel, formatMoney, parseMoney, minorToMajor, OfferDraftSchema } from '@lelelolo/vendor-core';")
p.replace_once("apps/vendor/app/catalog.tsx", "฿{minorToMajor(o.priceMinor)}", "{formatMoney(o.priceMinor)}")
p.replace_once("apps/vendor/app/catalog.tsx", "t('vc.priceBaht')", "t('vc.price', { currency: currencyLabel() })")
p.replace_once("apps/customer/app/request/new.tsx", "import { parseMoney, paymentLabel,", "import { currencyLabel, parseMoney, paymentLabel,")
p.replace_once("apps/customer/app/request/new.tsx", "label={t('c.new.budget')}", "label={t('c.new.budget', { currency: currencyLabel() })}")
p.replace_once("apps/vendor/app/(tabs)/requests.tsx", "import { etaMinutes, formatMoney,", "import { currencyLabel, etaMinutes, formatMoney,")
p.replace_once("apps/vendor/app/(tabs)/requests.tsx", "label={t('vr.yourPrice')}", "label={t('vr.yourPrice', { currency: currencyLabel() })}")
p.replace_once("apps/vendor/app/orders/[id].tsx", "import { parseMoney } from '@lelelolo/vendor-core';", "import { currencyLabel, parseMoney } from '@lelelolo/vendor-core';")
p.replace_once("apps/vendor/app/orders/[id].tsx", "label={t('vd.amountBaht')}", "label={t('vd.amount', { currency: currencyLabel() })}")
p.replace_once("apps/vendor/app/shopfront.tsx", "import { emptyCouponDraft, formatMoney,", "import { currencyLabel, emptyCouponDraft, formatMoney,")
p.replace_once("apps/vendor/app/shopfront.tsx", "t('shop.coupons.baht', { n: (c.amountOffMinor ?? 0) / 100 })", "t('shop.coupons.money', { amount: formatMoney(c.amountOffMinor ?? 0) })")
p.replace_once("apps/vendor/app/shopfront.tsx", "label={t('shop.coupons.amount')}", "label={t('shop.coupons.amount', { currency: currencyLabel() })}")
p.replace_once("apps/vendor/app/shopfront.tsx", "label={t('shop.coupons.min')}", "label={t('shop.coupons.min', { currency: currencyLabel() })}")
p.replace_once("apps/customer/src/components/FilterPanel.tsx", "import type { SortKey } from '@lelelolo/discovery';", "import type { SortKey } from '@lelelolo/discovery';\nimport { formatMoney, majorToMinor } from '@lelelolo/types';")
p.replace_once("apps/customer/src/components/FilterPanel.tsx", "t('f.priceUpTo', { n: b })", "t('f.priceUpTo', { amount: formatMoney(majorToMinor(b)) })")
p.replace_once("apps/customer/src/components/FilterPanel.tsx", "onPriceMax: (baht: number | undefined) => void;", "onPriceMax: (major: number | undefined) => void;")
p.replace_once("apps/customer/src/state/useLookAround.ts", "import type { GeoPoint } from '@lelelolo/types';", "import { majorToMinor, type GeoPoint } from '@lelelolo/types';")
p.replace_once("apps/customer/src/state/useLookAround.ts", "priceMaxMajor === undefined ? undefined : priceMaxMajor * 100", "priceMaxMajor === undefined ? undefined : majorToMinor(priceMaxMajor)")
p.replace_once("apps/customer/src/components/VendorCard.tsx", "import { formatDistance } from '@lelelolo/types';", "import { formatDistance, formatMoney } from '@lelelolo/types';")
p.replace_once("apps/customer/src/components/VendorCard.tsx", "translate('v.fromPrice', { n: Math.round(minor / 100) })", "translate('v.fromPrice', { amount: formatMoney(minor) })")
p.replace_once("packages/supabase/src/shopfront.ts", "import { translate } from '@lelelolo/i18n';", "import { translate } from '@lelelolo/i18n';\nimport { majorToMinor } from '@lelelolo/types';")
p.replace_once("packages/supabase/src/shopfront.ts", "draft.kind === 'amount' ? value * 100 : null", "draft.kind === 'amount' ? majorToMinor(value) : null")
p.replace_once("packages/supabase/src/shopfront.ts", "Number(draft.minTotalMajor) * 100", "majorToMinor(Number(draft.minTotalMajor))")

# ---------- 8. tests ----------
for amount, shown in [("30000", "฿300"), ("123456789", "฿1,234,567.89"), ("5", "฿0.05"), ("-150", "-฿1.50")]:
    p.replace_once("packages/types/src/booking.test.ts", f"formatMoney({amount})).toBe('{shown}')", f"formatMoney({amount}, 'THB')).toBe('{shown}')")
p.replace_once("packages/vendor-core/src/vendor.test.ts", "import { parseMoney, minorToMajor } from './money';",
 "import { setCountrySettings } from '@lelelolo/types';\nimport { parseMoney, minorToMajor } from './money';\n\nsetCountrySettings({ code: 'TH', currency: 'THB', language: 'th', timeZone: 'Asia/Bangkok', phoneCode: '+66', dateFormat: 'dmy', distanceUnit: 'km' });")
p.create("packages/types/src/money.test.ts", r"""import { afterEach, describe, expect, it } from 'vitest';
import { activeTimeZone, currencyDigits, deviceTimeZone, formatDistance, formatMoney, majorToMinor, minorToMajor, minorToPlain, parseCountrySettings, parseMoney, setCountrySettings } from './index';

const settings = (over: Record<string, string>) => parseCountrySettings({ code: 'XX', currency: 'USD', language: 'en', time_zone: 'America/New_York', phone_code: '+1', date_format: 'mdy', distance_unit: 'mi', ...over });
afterEach(() => setCountrySettings(null));

describe('money in any currency', () => {
  it('knows how many decimals each currency has', () => {
    expect([currencyDigits('THB'), currencyDigits('USD'), currencyDigits('JPY'), currencyDigits('VND'), currencyDigits('KWD')]).toEqual([2, 2, 0, 0, 3]);
  });
  it('shows an amount in its own currency', () => {
    expect(formatMoney(30000, 'THB')).toBe('฿300');
    expect(formatMoney(123450, 'USD')).toBe('$1,234.50');
    expect(formatMoney(500, 'JPY')).toBe('¥500');
    expect(formatMoney(50000, 'VND')).toBe('₫50,000');
    expect(formatMoney(1234, 'KWD').endsWith('1.234')).toBe(true);
    expect(formatMoney(-150, 'THB')).toBe('-฿1.50');
  });
  it('follows the Country when no currency is given, and shows only the number before the settings are known', () => {
    expect(formatMoney(35000)).toBe('350');
    setCountrySettings(settings({}));
    expect(formatMoney(35000)).toBe('$350');
    expect(formatMoney(35000, 'THB')).toBe('฿350');
  });
  it('reads what a person types, with the decimals of that currency', () => {
    expect(parseMoney('1,200.05', 'USD')).toBe(120005);
    expect(parseMoney('$99', 'USD')).toBe(9900);
    expect(parseMoney('500', 'JPY')).toBe(500);
    expect(parseMoney('5.5', 'JPY')).toBeNull();
    expect(parseMoney('1.2345', 'KWD')).toBeNull();
    expect(parseMoney('1.234', 'KWD')).toBe(1234);
    for (const bad of ['', 'abc', '-5', '1.234', '1..2']) expect(parseMoney(bad, 'THB'), bad).toBeNull();
  });
  it('converts for fields and files', () => {
    expect(minorToMajor(35050, 'THB')).toBe('350.50');
    expect(minorToMajor(120000, 'THB')).toBe('1,200');
    expect(minorToPlain(120000, 'JPY')).toBe('120000');
    expect(minorToPlain(120050, 'USD')).toBe('1200.50');
    expect(majorToMinor(300, 'THB')).toBe(30000);
    expect(majorToMinor(300, 'JPY')).toBe(300);
  });
});

describe('the Country settings', () => {
  it('are read from the database row and refused when they are not what it promises', () => {
    expect(settings({})).toEqual({ code: 'XX', currency: 'USD', language: 'en', timeZone: 'America/New_York', phoneCode: '+1', dateFormat: 'mdy', distanceUnit: 'mi' });
    expect(settings({ currency: 'dollars' })).toBeNull();
    expect(settings({ phone_code: '1' })).toBeNull();
    expect(parseCountrySettings(null)).toBeNull();
  });
  it('give the time zone, and the phone own zone until they are known', () => {
    expect(activeTimeZone()).toBe(deviceTimeZone());
    setCountrySettings(settings({ time_zone: 'Asia/Tokyo' }));
    expect(activeTimeZone()).toBe('Asia/Tokyo');
  });
  it('switch distances to miles', () => {
    expect(formatDistance(1540)).toBe('1.5 km');
    setCountrySettings(settings({}));
    expect(formatDistance(1609)).toBe('1.0 mi');
    expect(formatDistance(10)).toBe('0.1 mi');
  });
});
""")
p.apply()
