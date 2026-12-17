"""Patch 256: discount price in the apps and the shop page. Vendor catalog gets Normal price, Discount price and Discount ends on; Customers pay and see the live discount with the Normal price struck through (follows PictureCard / Card / nativeText patterns in packages/ui and the order screen)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("256_discount_price_apps")

# ---- types: one reader of price + discount + end day ----
p.create("packages/types/src/offerPrice.ts", r"""import { translate } from '@lelelolo/i18n';
import { todayInZone } from './dateRange';

/** What a Customer pays for one unit and what to show: the Normal price, the Discount price while it is live, and the percent saved. */
export type OfferPrice = { normalMinor: number; payMinor: number; discounted: boolean; percent: number | null };

/** A discount is live until the end of its last day (the Country's / territory's time zone), the same rule the database applies when it charges. */
export const offerPrice = (normalMinor: number, discountMinor: number | null | undefined, endsOn: string | null | undefined, today: string = todayInZone()): OfferPrice => {
  const live = discountMinor !== null && discountMinor !== undefined && discountMinor < normalMinor && (endsOn === null || endsOn === undefined || endsOn >= today);
  if (!live) return { normalMinor, payMinor: normalMinor, discounted: false, percent: null };
  return { normalMinor, payMinor: discountMinor, discounted: true, percent: normalMinor > 0 ? Math.round(((normalMinor - discountMinor) * 100) / normalMinor) : null };
};

/** Entered by a Vendor: the Discount price must be below the Normal price. Empty (null) is fine. */
export const discountProblem = (normalMinor: number, discountMinor: number | null): string | null =>
  discountMinor !== null && discountMinor >= normalMinor ? translate('field.err.discount') : null;
""")
p.replace_once("packages/types/src/index.ts", "export * from './dateRange';", "export * from './dateRange';\nexport * from './offerPrice';")

# ---- types: OfferFront and PublicShop carry the discount ----
S = "packages/types/src/shopfront.ts"
p.replace_once(S, "  id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), duration_minutes: z.number().int().nullable().optional(),\n  section_id:", "  id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), duration_minutes: z.number().int().nullable().optional(),\n  discount_price_minor: z.number().int().nullable().optional(), discount_ends_on: z.string().nullable().optional(),\n  section_id:")
p.replace_once(S, "export type OfferFront = { id: string; title: string; priceMinor: number;", "/** priceMinor is the Normal price; payMinor is what is charged today (the Discount price while it is live). */\nexport type OfferFront = { id: string; title: string; priceMinor: number; payMinor: number; discountPercent: number | null;")
p.replace_once(S, "  return { id: r.id, title: r.title, priceMinor: r.price_minor, durationMinutes:", "  const price = offerPrice(r.price_minor, r.discount_price_minor, r.discount_ends_on);\n  return { id: r.id, title: r.title, priceMinor: r.price_minor, payMinor: price.payMinor, discountPercent: price.percent, durationMinutes:")
p.replace_once(S, "offers: z.array(z.object({ id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), section_id:", "offers: z.array(z.object({ id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), discount_price_minor: z.number().int().nullable().optional(), discount_percent: z.number().int().nullable().optional(), section_id:")
p.replace_once("packages/supabase/src/shopfront.ts", "const OFFER_COLUMNS = 'id, title, price_minor, duration_minutes,", "const OFFER_COLUMNS = 'id, title, price_minor, discount_price_minor, discount_ends_on, duration_minutes,")

# ---- vendor side: the draft carries the discount ----
p.replace_once("packages/vendor-core/src/shop.ts", "  priceMinor: z.number().int().nonnegative(),\n  priceIsFrom", "  priceMinor: z.number().int().nonnegative(),\n  /** Discount price (below the Normal price) and the last day it applies (yyyy-mm-dd); both optional. */\n  discountPriceMinor: z.number().int().nonnegative().nullable().optional(),\n  discountEndsOn: z.string().regex(/^\\d{4}-\\d{2}-\\d{2}$/).nullable().optional(),\n  priceIsFrom")
D = "packages/supabase/src/shop.ts"
p.replace_once(D, "id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), price_is_from: z.boolean(),", "id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), discount_price_minor: z.number().int().nullable().optional(), discount_ends_on: z.string().nullable().optional(), price_is_from: z.boolean(),")
p.replace_once(D, "id: o.id ?? null, title: o.title, priceMinor: o.priceMinor, priceIsFrom:", "id: o.id ?? null, title: o.title, priceMinor: o.priceMinor, discountPriceMinor: o.discountPriceMinor ?? null, discountEndsOn: o.discountEndsOn ?? null, priceIsFrom:")
p.replace_once(D, "client.from('offers').select('id, title, price_minor, price_is_from,", "client.from('offers').select('id, title, price_minor, discount_price_minor, discount_ends_on, price_is_from,")
p.replace_once(D, "id: x.id, title: x.title, priceMinor: x.price_minor, priceIsFrom:", "id: x.id, title: x.title, priceMinor: x.price_minor, discountPriceMinor: x.discount_price_minor ?? null, discountEndsOn: x.discount_ends_on ?? null, priceIsFrom:")

# ---- ui: the shared price tag ----
p.create("packages/ui/src/PriceTag.tsx", r"""import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';

/** A price with its sale: the price to pay in the main style, the Normal price small and struck through, and the percent saved. Used wherever a Customer sees a discounted price. */
export const PriceTag = ({ pay, normal, percent }: { pay?: string; normal?: string; percent?: number | null }) => {
  const t = useT();
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap', gap: spacing.sm }}>
      {pay ? <Text style={{ ...nativeText.h3, color: colors.primaryInk }}>{pay}</Text> : null}
      {normal ? <Text accessibilityLabel={normal} style={{ ...nativeText.caption, textDecorationLine: 'line-through' }}>{normal}</Text> : null}
      {percent ? <Text style={{ ...nativeText.label, color: colors.danger }}>{t('price.off', { n: percent })}</Text> : null}
    </View>
  );
};
""")
p.replace_once("packages/ui/src/index.ts", "export * from './HomeViews';", "export * from './HomeViews';\nexport * from './PriceTag';")

# ---- vendor catalog screen ----
V = "apps/vendor/app/catalog.tsx"
p.replace_once(V, "import { paymentLabel, paymentMethods, serviceLocations,", "import { discountProblem, isCalendarDay, offerPrice, paymentLabel, paymentMethods, serviceLocations,")
p.replace_once(V, "import { Button, Card, Chip, Screen, TextField, ToggleSwitch } from '@lelelolo/ui';", "import { Button, Card, Chip, PriceTag, Screen, TextField, ToggleSwitch } from '@lelelolo/ui';")
p.replace_once(V, "  const [price, setPrice] = useState('');\n", "  const [price, setPrice] = useState('');\n  const [discount, setDiscount] = useState('');\n  const [discountEnds, setDiscountEnds] = useState('');\n")
p.replace_once(V, "    const minutes = duration.trim() === '' ? undefined : Number(duration);", """    const discountMinor = discount.trim() === '' ? null : parseMoney(discount);
    if (discount.trim() !== '' && discountMinor === null) { setError(t('vc.priceFormat')); return; }
    const belowProblem = discountProblem(priceMinor, discountMinor);
    if (belowProblem) { setError(belowProblem); return; }
    if (discountEnds.trim() !== '' && (discountMinor === null || !isCalendarDay(discountEnds.trim()))) { setError(t('vc.discountEnds.bad')); return; }
    const minutes = duration.trim() === '' ? undefined : Number(duration);""")
p.replace_once(V, "OfferDraftSchema.safeParse({ title, priceMinor, priceIsFrom: isFrom,", "OfferDraftSchema.safeParse({ title, priceMinor, discountPriceMinor: discountMinor, discountEndsOn: discountEnds.trim() === '' ? null : discountEnds.trim(), priceIsFrom: isFrom,")
p.replace_once(V, "setTitle(''); setPrice('');", "setTitle(''); setPrice(''); setDiscount(''); setDiscountEnds('');")
p.replace_once(V, "          <Text style={{ ...nativeText.bodyMuted }}>{o.priceIsFrom ? t('vc.from') : ''}{formatMoney(o.priceMinor)}{o.durationMinutes",
 "          {offerPrice(o.priceMinor, o.discountPriceMinor, o.discountEndsOn).discounted ? <PriceTag pay={formatMoney(o.discountPriceMinor ?? 0)} normal={formatMoney(o.priceMinor)} percent={offerPrice(o.priceMinor, o.discountPriceMinor, o.discountEndsOn).percent} /> : null}\n          <Text style={{ ...nativeText.bodyMuted }}>{o.priceIsFrom ? t('vc.from') : ''}{offerPrice(o.priceMinor, o.discountPriceMinor, o.discountEndsOn).discounted ? '' : formatMoney(o.priceMinor)}{o.durationMinutes")
p.replace_once(V, "      <TextField kind=\"integer\" label={t('vc.duration')}", "      <TextField kind=\"money\" label={t('vc.discount', { currency: currencyLabel() })} value={discount} onChangeText={setDiscount} keyboardType=\"decimal-pad\" />\n      <TextField label={t('vc.discountEnds')} value={discountEnds} onChangeText={setDiscountEnds} keyboardType=\"numbers-and-punctuation\" placeholder=\"2026-12-31\" maxLength={10} />\n      <TextField kind=\"integer\" label={t('vc.duration')}")

# ---- customer order screen ----
O = "apps/customer/app/order/[vendorId].tsx"
p.replace_once(O, "import { BottomSheet, Button, Card, Chip, PictureCard, Screen,", "import { BottomSheet, Button, Card, Chip, PictureCard, PriceTag, Screen,")
p.replace_once(O, "sum + o.priceMinor * (qty[o.id] ?? 0)", "sum + o.payMinor * (qty[o.id] ?? 0)")
p.replace_once(O, "line={t('c.place.priceDuration', { price: formatMoney(o.priceMinor), minutes: o.durationMinutes ?? 60 })} tag=", "line={t('c.place.priceDuration', { price: formatMoney(o.payMinor), minutes: o.durationMinutes ?? 60 })} tag=")
p.replace_once(O, "          <Text style={{ ...nativeText.bodyMuted }}>{t('c.place.priceDuration', { price: formatMoney(o.priceMinor), minutes: o.durationMinutes ?? 60 })}</Text>",
 "          <Text style={{ ...nativeText.bodyMuted }}>{t('c.place.priceDuration', { price: formatMoney(o.payMinor), minutes: o.durationMinutes ?? 60 })}</Text>\n          {o.payMinor < o.priceMinor ? <PriceTag normal={formatMoney(o.priceMinor)} percent={o.discountPercent} /> : null}")

# ---- website shop page ----
W = "apps/web/src/app/shop/[id]/page.tsx"
p.replace_once(W, "{g.items.map((o) => <div key={o.id}>{o.title} · {formatMoney(o.price_minor)}{o.sold_out ? ' (sold out)' : ''}</div>)}",
 "{g.items.map((o) => <div key={o.id}>{o.title} · {o.discount_price_minor != null ? <><b>{formatMoney(o.discount_price_minor)}</b> <s>{formatMoney(o.price_minor)}</s>{o.discount_percent ? ` -${o.discount_percent}%` : ''}</> : formatMoney(o.price_minor)}{o.sold_out ? ' (sold out)' : ''}</div>)}")

# ---- texts ----
E = "packages/i18n/src/messages/en.ts"
p.replace_once(E, "  'vc.price': 'Price in {{currency}}',", "  'vc.price': 'Normal price ({{currency}})',\n  'vc.discount': 'Discount price ({{currency}}, optional)',\n  'vc.discountEnds': 'Discount ends on (yyyy-mm-dd, optional)',\n  'vc.discountEnds.bad': 'The end day needs a discount price and a real date like 2026-12-31',\n  'price.off': '-{{n}}%',")
p.replace_once(E, "  'field.err.date': 'Pick a real date',", "  'field.err.date': 'Pick a real date',\n  'field.err.discount': 'The discount price must be below the normal price',")
T = "packages/i18n/src/messages/th.ts"
p.replace_once(T, "  'vc.price': 'ราคาเป็น {{currency}}',", "  'vc.price': 'ราคาปกติ ({{currency}})',\n  'vc.discount': 'ราคาลด ({{currency}} ไม่บังคับ)',\n  'vc.discountEnds': 'ลดราคาถึงวันที่ (ปปปป-ดด-วว ไม่บังคับ)',\n  'vc.discountEnds.bad': 'วันสิ้นสุดต้องมีราคาลด และเป็นวันที่จริง เช่น 2026-12-31',\n  'price.off': '-{{n}}%',")
p.replace_once(T, "  'field.err.date': 'เลือกวันที่ที่มีอยู่จริง',", "  'field.err.date': 'เลือกวันที่ที่มีอยู่จริง',\n  'field.err.discount': 'ราคาลดต้องต่ำกว่าราคาปกติ',")

# ---- tests ----
p.create("packages/types/src/offerPrice.test.ts", r"""import { describe, expect, it } from 'vitest';
import { discountProblem, offerPrice, toOfferFront } from './index';

describe('offer price', () => {
  it('charges the normal price without a discount', () => {
    expect(offerPrice(30000, null, null, '2026-12-16')).toEqual({ normalMinor: 30000, payMinor: 30000, discounted: false, percent: null });
    expect(offerPrice(30000, undefined, undefined, '2026-12-16').discounted).toBe(false);
  });
  it('charges the discount through its last day, then the normal price', () => {
    expect(offerPrice(30000, 20000, null, '2026-12-16')).toEqual({ normalMinor: 30000, payMinor: 20000, discounted: true, percent: 33 });
    expect(offerPrice(30000, 20000, '2026-12-16', '2026-12-16').payMinor).toBe(20000);
    expect(offerPrice(30000, 20000, '2026-12-15', '2026-12-16').payMinor).toBe(30000);
  });
  it('ignores a discount that is not below the normal price', () => {
    expect(offerPrice(30000, 30000, null, '2026-12-16').discounted).toBe(false);
    expect(offerPrice(30000, 40000, null, '2026-12-16').discounted).toBe(false);
  });
  it('wants the discount below the normal price when a Vendor types it', () => {
    expect(discountProblem(30000, null)).toBeNull();
    expect(discountProblem(30000, 29999)).toBeNull();
    expect(discountProblem(30000, 30000)).not.toBeNull();
  });
  it('the shop front offer carries what to charge today', () => {
    const row = { id: '123e4567-e89b-12d3-a456-426614174000', title: 'Fix tap', price_minor: 30000, discount_price_minor: 15000, discount_ends_on: null };
    expect(toOfferFront(row)).toMatchObject({ priceMinor: 30000, payMinor: 15000, discountPercent: 50 });
    expect(toOfferFront({ ...row, discount_price_minor: null })).toMatchObject({ priceMinor: 30000, payMinor: 30000, discountPercent: null });
  });
});
""")
p.apply()
