"""Patch 299 - Services and Products are separate (migration 0110), each item saved on its own; plan, status, changelog and checklist.
Follows docs/MASTER_PLAN.md: Offer type service | product with stock; "a catalog of services and products".
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-30_299_services_and_products.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch, ROOT

p = Patch('299_services_and_products')

p.create('apps/vendor/app/products.tsx', '''import { ItemManager } from '../src/components/ItemManager';

export default function Products() {
  return <ItemManager type="product" />;
}
''')

p.create('apps/vendor/app/services.tsx', '''import { ItemManager } from '../src/components/ItemManager';

export default function Services() {
  return <ItemManager type="service" />;
}
''')

p.create('apps/vendor/src/components/ItemForm.tsx', '''import { useState } from 'react';
import { Text, View } from 'react-native';
import { labelMap, messageText, useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { discountProblem, isCalendarDay, minorToPlain, paymentLabel, paymentMethods, type ItemType, type PaymentMethodValue, type ServiceLocationValue } from '@lelelolo/types';
import { Button, Chip, TextField, ToggleSwitch } from '@lelelolo/ui';
import { currencyLabel, locationsFor, OfferDraftSchema, parseMoney, type OfferDraft } from '@lelelolo/vendor-core';
import { useEnabledPaymentMethods } from '../state/useEnabledPaymentMethods';

export const LOCATION_LABEL: Readonly<Record<ServiceLocationValue, string>> = labelMap({
  at_customer: 'vc.loc.at_customer', at_vendor: 'vc.loc.at_vendor', either: 'vc.loc.either', vendor_delivers: 'vc.loc.vendor_delivers', online: 'vc.loc.online',
});

type Props = {
  type: ItemType;
  /** The item being edited; without it the form adds a new one. */
  item?: OfferDraft;
  busy: boolean;
  /** Resolves to an error message, or null when it was saved. */
  onSave: (draft: OfferDraft) => Promise<string | null>;
  onCancel?: () => void;
};

/** Add or edit one service or product. A service has a duration, a product has stock. */
export const ItemForm = ({ type, item, busy, onSave, onCancel }: Props) => {
  const t = useT();
  const enabledPayments = useEnabledPaymentMethods();
  const isProduct = type === 'product';
  const [title, setTitle] = useState(item?.title ?? '');
  const [price, setPrice] = useState(item ? minorToPlain(item.priceMinor) : '');
  const [discount, setDiscount] = useState(item?.discountPriceMinor != null ? minorToPlain(item.discountPriceMinor) : '');
  const [discountEnds, setDiscountEnds] = useState(item?.discountEndsOn ?? '');
  const [duration, setDuration] = useState(item?.durationMinutes ? String(item.durationMinutes) : '');
  const [stock, setStock] = useState(item?.stock != null ? String(item.stock) : '');
  const [isFrom, setIsFrom] = useState(item?.priceIsFrom ?? false);
  const [location, setLocation] = useState<ServiceLocationValue>(item?.serviceLocation ?? locationsFor[type][0] ?? 'either');
  const [payments, setPayments] = useState<PaymentMethodValue[]>(item?.paymentMethods ?? ['cash']);
  const [error, setError] = useState<string | null>(null);

  // An older service may still use a place that new services no longer offer, or have a stock count: keep both editable.
  const places = locationsFor[type].includes(location) ? locationsFor[type] : [...locationsFor[type], location];
  const showStock = isProduct || item?.stock != null;

  const save = async () => {
    const priceMinor = parseMoney(price);
    if (priceMinor === null) { setError(t('vc.priceFormat')); return; }
    const discountMinor = discount.trim() === '' ? null : parseMoney(discount);
    if (discount.trim() !== '' && discountMinor === null) { setError(t('vc.priceFormat')); return; }
    const belowProblem = discountProblem(priceMinor, discountMinor);
    if (belowProblem) { setError(belowProblem); return; }
    if (discountEnds.trim() !== '' && (discountMinor === null || !isCalendarDay(discountEnds.trim()))) { setError(t('vc.discountEnds.bad')); return; }
    const minutes = isProduct || duration.trim() === '' ? undefined : Number(duration);
    if (minutes !== undefined && (!Number.isInteger(minutes) || minutes <= 0)) { setError(t('vc.minutesFormat')); return; }
    const count = stock.trim() === '' ? null : Number(stock);
    if (count !== null && (!Number.isInteger(count) || count < 0)) { setError(t('shop.stock.hint')); return; }
    const parsed = OfferDraftSchema.safeParse({
      ...item, type, title, priceMinor, discountPriceMinor: discountMinor, discountEndsOn: discountEnds.trim() === '' ? null : discountEnds.trim(), priceIsFrom: isFrom,
      durationMinutes: minutes, stock: count, serviceLocation: location, paymentMethods: payments.filter((m) => enabledPayments.includes(m)),
    });
    if (!parsed.success) { setError(messageText(parsed.error.issues[0]?.message, 'vc.checkDetails')); return; }
    setError(await onSave(parsed.data));
  };

  return (
    <View style={{ gap: spacing.md }}>
      <Text style={{ ...nativeText.h2 }}>{t(item ? (isProduct ? 'vc.editProduct' : 'vc.editService') : isProduct ? 'vc.addProduct' : 'vc.addService')}</Text>
      <TextField label={t('vc.title')} value={title} onChangeText={setTitle} maxLength={120} />
      <TextField kind="money" label={t('vc.price', { currency: currencyLabel() })} value={price} onChangeText={setPrice} keyboardType="decimal-pad" placeholder="350" />
      <TextField kind="money" label={t('vc.discount', { currency: currencyLabel() })} value={discount} onChangeText={setDiscount} keyboardType="decimal-pad" />
      <TextField label={t('vc.discountEnds')} value={discountEnds} onChangeText={setDiscountEnds} keyboardType="numbers-and-punctuation" placeholder="2026-12-31" maxLength={10} />
      {isProduct ? null : <TextField kind="integer" label={t('vc.duration')} value={duration} onChangeText={setDuration} keyboardType="number-pad" placeholder="60" maxLength={4} />}
      {showStock ? <TextField kind="integer" label={t('shop.stock')} value={stock} onChangeText={setStock} keyboardType="number-pad" placeholder={t('shop.stock.hint')} maxLength={5} /> : null}
      <ToggleSwitch label={t('vc.isFrom')} value={isFrom} onValueChange={setIsFrom} />
      <Text style={{ ...nativeText.h3 }}>{t(isProduct ? 'vc.howGet' : 'vc.where')}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {places.map((l) => <Chip key={l} label={LOCATION_LABEL[l]} selected={l === location} onPress={() => setLocation(l)} />)}
      </View>
      <Text style={{ ...nativeText.h3 }}>{t('vc.howPay')}</Text>
      {paymentMethods.filter((m) => enabledPayments.includes(m)).map((m) => (
        <ToggleSwitch key={m} label={paymentLabel[m]} value={payments.includes(m)} onValueChange={(on) => setPayments((p) => (on ? [...p, m] : p.filter((x) => x !== m)))} />
      ))}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      <Button label={item ? t('common.save') : t('vc.add')} disabled={busy} onPress={() => { void save(); }} />
      {onCancel ? <Button label={t('common.cancel')} variant="secondary" disabled={busy} onPress={onCancel} /> : null}
    </View>
  );
};
''')

p.create('apps/vendor/src/components/ItemManager.tsx', '''import * as ImagePicker from 'expo-image-picker';
import { useState } from 'react';
import { Image, Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, radius } from '@lelelolo/tokens';
import { offerPrice, type ItemType } from '@lelelolo/types';
import { Button, Card, confirmAction, PriceTag, Screen, ToggleSwitch } from '@lelelolo/ui';
import { formatMoney, isSameOffer, moveToProducts, type OfferDraft } from '@lelelolo/vendor-core';
import { useApis, useAuth } from '../state/AuthProvider';
import { useVendor } from '../state/VendorProvider';
import { ItemForm, LOCATION_LABEL } from './ItemForm';

/** The vendor's Services or Products: the list, and a form to add one. Every change is saved on its own. */
export const ItemManager = ({ type }: { type: ItemType }) => {
  const t = useT();
  const { state, dispatch, sync } = useVendor();
  const apis = useApis();
  const { userId } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState<OfferDraft | null>(null);
  const [added, setAdded] = useState(0); // a new key empties the form after each item added
  const isProduct = type === 'product';
  const items = state.offers.filter((o) => o.type === type);

  const act = async (job: () => Promise<string | null>): Promise<string | null> => {
    setBusy(true); setError(null);
    const problem = await job();
    setBusy(false);
    return problem;
  };
  const change = async (before: OfferDraft, next: OfferDraft) => { setError(await act(() => sync.saveItem(next, before))); };

  const changePhoto = async (o: OfferDraft) => {
    const offerId = o.id;
    if (!apis || !userId || !offerId) return;
    setError(null);
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) { setError(t('vp.allowPhotos')); return; }
    const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], allowsEditing: true, aspect: [4, 3], quality: 0.7 });
    const uri = res.assets?.[0]?.uri;
    if (res.canceled || !uri) return;
    setError(await act(async () => {
      const r = await apis.shopFront.uploadOfferPhoto(userId, offerId, uri);
      if (r.ok) dispatch({ type: 'change_offer', before: o, offer: { ...o, photoPath: r.data } });
      return r.ok ? null : r.message;
    }));
  };
  const removePhoto = async (o: OfferDraft) => {
    const offerId = o.id;
    if (!apis || !offerId) return;
    setError(await act(async () => {
      const r = await apis.shopFront.clearOfferPhoto(offerId);
      if (r.ok) dispatch({ type: 'change_offer', before: o, offer: { ...o, photoPath: null } });
      return r.ok ? null : r.message;
    }));
  };
  const remove = async (o: OfferDraft) => {
    if (await confirmAction(o.title, t('vc.removeAsk'), t('vc.remove'))) setError(await act(() => sync.removeItem(o)));
  };
  const move = async (o: OfferDraft) => {
    if (await confirmAction(t('vc.moveToProducts'), t('vc.moveToProducts.help'), t('vc.moveToProducts'))) await change(o, moveToProducts(o));
  };

  return (
    <Screen scroll>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {items.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t(isProduct ? 'vc.noProducts' : 'vc.noServices')}</Text> : null}
      {items.map((o, i) => {
        const price = offerPrice(o.priceMinor, o.discountPriceMinor, o.discountEndsOn);
        const facts = [
          `${o.priceIsFrom ? t('vc.from') : ''}${formatMoney(price.payMinor)}${!isProduct && o.durationMinutes ? t('vc.minShort', { n: o.durationMinutes }) : ''}`,
          LOCATION_LABEL[o.serviceLocation],
          ...(o.stock != null ? [`${t('shop.stock')}: ${o.stock}`] : []),
        ];
        if (editing && isSameOffer(editing, o)) {
          return (
            <Card key={o.id ?? `draft-${i}`}>
              <ItemForm type={type} item={editing} busy={busy} onCancel={() => setEditing(null)}
                onSave={async (next) => { const problem = await act(() => sync.saveItem(next, editing)); if (!problem) setEditing(null); return problem; }} />
            </Card>
          );
        }
        return (
          <Card key={o.id ?? `draft-${i}`}>
            {apis && o.photoPath ? <Image accessibilityIgnoresInvertColors source={{ uri: apis.shopFront.imageUrl(o.photoPath) }} style={{ width: '100%', aspectRatio: 4 / 3, borderRadius: radius.md, backgroundColor: colors.border }} /> : null}
            <Text style={{ ...nativeText.h2 }}>{o.title}</Text>
            {price.discounted ? <PriceTag normal={formatMoney(o.priceMinor)} percent={price.percent} /> : null}
            <Text style={{ ...nativeText.bodyMuted }}>{facts.join(' · ')}</Text>
            <ToggleSwitch label={o.active ? t('vc.shown') : t('vc.hidden')} value={o.active} disabled={busy} onValueChange={(active) => { void change(o, { ...o, active }); }} />
            <Button label={t(isProduct ? 'vc.editProduct' : 'vc.editService')} variant="secondary" disabled={busy} onPress={() => setEditing(o)} />
            {o.id ? (
              <>
                <Button label={o.photoPath ? t('vc.photo.change') : t('vc.photo.add')} variant="secondary" disabled={busy} onPress={() => { void changePhoto(o); }} />
                {o.photoPath ? <Button label={t('vc.photo.remove')} variant="secondary" disabled={busy} onPress={() => { void removePhoto(o); }} /> : null}
              </>
            ) : <Text style={{ ...nativeText.caption }}>{t('vc.photo.saveFirst')}</Text>}
            {isProduct ? null : <Button label={t('vc.moveToProducts')} variant="secondary" disabled={busy} onPress={() => { void move(o); }} />}
            <Button label={t('vc.remove')} variant="secondary" disabled={busy} onPress={() => { void remove(o); }} />
          </Card>
        );
      })}
      <Card>
        <ItemForm key={added} type={type} busy={busy} onSave={async (next) => { const problem = await act(() => sync.saveItem(next)); if (!problem) setAdded((n) => n + 1); return problem; }} />
      </Card>
    </Screen>
  );
};
''')

p.create('packages/db-tests/src/servicesProducts.test.ts', '''import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

const CAT = '00000000-0000-4000-8000-000000000101';
const CAT2 = '00000000-0000-4000-8000-000000000102';
const q = (v: unknown) => `'${JSON.stringify(v).replace(/'/g, "''")}'::jsonb`;
const service = (x: Record<string, unknown> = {}) => ({ type: 'service', title: 'Haircut', priceMinor: 30000, durationMinutes: 45, serviceLocation: 'at_vendor', paymentMethods: ['cash'], active: true, ...x });
const product = (x: Record<string, unknown> = {}) => ({ type: 'product', title: 'Shampoo', priceMinor: 12000, serviceLocation: 'vendor_delivers', paymentMethods: ['cash'], active: true, stock: 5, ...x });
const save = async (o: unknown, who: string = ID.vendorA) => (await as<{ id: string }>(db, who, `select public.save_offer(${q(o)}) as id`))[0]!.id;
const saveError = (o: unknown, who: string = ID.vendorA) => errorOf(db, who, `select public.save_offer(${q(o)})`);
const row = async (id: string) => (await db.query<Record<string, unknown>>(`select * from offers where id = '${id}'`)).rows[0]!;
const order = async (items: [string, number][], start: string | null = null) =>
  (await as<{ id: string }>(db, ID.custA, `select public.place_order('${ID.vendorA}', ${q(items.map(([offer_id, quantity]) => ({ offer_id, quantity })))}, ${start ?? 'null'}, 'cash') as id`))[0]!.id;
const TOMORROW_10 = `(((now() at time zone 'Asia/Bangkok')::date + 1 + time '10:00') at time zone 'Asia/Bangkok')`;

describe('saving a service or a product', () => {
  it('keeps the type; a product has stock and never a duration', async () => {
    expect(await row(await save(service()))).toMatchObject({ type: 'service', duration_minutes: 45, stock: null, category_id: ID.cat, franchise_id: ID.fA });
    expect(await row(await save(product({ durationMinutes: 60 })))).toMatchObject({ type: 'product', duration_minutes: null, stock: 5 });
  });
  it('editing does not undo stock sold meanwhile, unless the vendor typed a new number', async () => {
    const id = await save(product());
    await order([[id, 2]]);
    const { stock: _unsent, ...edit } = product({ id, title: 'Shampoo 200 ml' });
    await save(edit);
    expect(await row(id)).toMatchObject({ title: 'Shampoo 200 ml', stock: 3 });
    await save({ ...edit, stock: 20 });
    expect((await row(id))['stock']).toBe(20);
    await save({ ...edit, stock: null });
    expect((await row(id))['stock']).toBeNull();
  });
  it('moves a service to products, and keeps the type when it is not sent', async () => {
    const id = await save(service());
    await save(service({ id, type: 'product' }));
    expect(await row(id)).toMatchObject({ type: 'product', duration_minutes: null });
    const { type: _unsent, ...untyped } = service({ id });
    await save(untyped);
    expect((await row(id))['type']).toBe('product');
  });
  it('refuses bad data, other vendors, customers and visitors', async () => {
    expect(await saveError(product({ type: 'event' }))).toContain('unknown item type');
    expect(await saveError(product({ stock: -1 }))).toContain('stock cannot be negative');
    expect(await saveError(product({ priceMinor: undefined }))).toContain('invalid price');
    expect(await saveError(product({ id: ID.offerA2 }))).toContain('unknown offer');
    expect(await saveError(product(), ID.custA)).toContain('only vendors');
    expect(await saveError(product(), 'anon')).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `select app.write_offer((select v from vendors v where id = '${ID.vendorA2}'), ${q(product())})`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `select public.remove_offer('${ID.offerA2}')`)).toContain('unknown offer');
  });
});

describe('each item is saved on its own', () => {
  const basics = (x: Record<string, unknown> = {}) => ({ shopName: 'Shop A', categoryId: CAT, lat: 13.75, lng: 100.5, schedule: [{ weekday: 1, start: '09:00', end: '17:00' }], ...x });
  it('saving the shop details leaves items alone, and items follow a new category', async () => {
    const id = await save(product());
    await as(db, ID.vendorA, `select public.save_vendor_shop(${q(basics({ categoryId: CAT2 }))})`);
    expect(await row(id)).toMatchObject({ active: true, removed_at: null, category_id: CAT2 });
    expect(await row(ID.offerA)).toMatchObject({ active: true, category_id: CAT2 });
  });
  it('removed is not the same as hidden', async () => {
    const hidden = await save(product({ active: false }));
    const gone = await save(product({ title: 'Old' }));
    await as(db, ID.vendorA, `select public.remove_offer('${gone}')`);
    expect((await row(hidden))['removed_at']).toBeNull();
    expect((await row(gone))['removed_at']).not.toBeNull();
    expect((await row(gone))['active']).toBe(false);
    expect(await saveError(product({ id: gone }))).toContain('unknown offer');
  });
  it('the shop front changes the section and the switch without touching the stock', async () => {
    const id = await save(product());
    await as(db, ID.vendorA, `select public.set_offer_section('${id}', null, false)`);
    expect(await row(id)).toMatchObject({ available: false, stock: 5 });
    expect(await errorOf(db, ID.vendorA2, `select public.set_offer_section('${id}', null, true)`)).toContain('offer not found');
  });
});

describe('ordering', () => {
  it('products add no time: a service and three products book only the service', async () => {
    const s = await save(service({ durationMinutes: 45 }));
    const p = await save(product());
    const id = await order([[s, 1], [p, 3]], TOMORROW_10);
    const o = (await db.query<{ m: number; locked_price_minor: number }>(`select extract(epoch from booked_end - booked_start)::integer / 60 as m, locked_price_minor from orders where id = '${id}'`)).rows[0]!;
    expect(o).toEqual({ m: 45, locked_price_minor: 66000 });
    expect((await row(p))['stock']).toBe(2);
  });
  it('an order with only products is placed without a time, and a time is refused', async () => {
    const p = await save(product());
    expect(await errorOf(db, ID.custA, `select public.place_order('${ID.vendorA}', ${q([{ offer_id: p, quantity: 1 }])}, ${TOMORROW_10}, 'cash')`)).toContain('only products');
    const id = await order([[p, 1]]);
    expect((await db.query<{ booked_start: string | null }>(`select booked_start from orders where id = '${id}'`)).rows[0]!.booked_start).toBeNull();
  });
  it('the public shop page says which items are products', async () => {
    await save(product());
    const shop = (await as<{ r: { offers: { title: string; type: string }[] } }>(db, 'anon', `select public.public_shop('${ID.vendorA}') as r`))[0]!.r;
    expect(shop.offers.map((o) => [o.title, o.type])).toEqual([['Fix tap', 'service'], ['Shampoo', 'product']]);
  });
});
''')

p.create('supabase/migrations/0110_services_and_products.sql', '''-- Services and Products are separate (MASTER_PLAN: Offer has type service | product; "a catalog of services and products").
-- Before this, save_vendor_shop never stored a type, so every item was a service and the Products filter found nothing.
-- 1. The type is saved; a product has no duration and never uses the vendor's booking time; its Stock is saved with it.
-- 2. Each item is saved on its own (save_offer, remove_offer), so a phone with an old copy of the shop can no longer
--    undo an item that was added or changed somewhere else.
-- 3. removed_at tells "removed" from "hidden": both were active = false, so removed items came back as hidden on a new phone.
-- Existing items stay services; the vendor moves them with Move to Products.

alter table offers add column removed_at timestamptz;
alter table offers add constraint offers_removed_not_active check (removed_at is null or not active);

-- Checks and writes one service or product of vendor v. Not callable by the apps: save_offer and save_vendor_shop decide who v is.
create function app.write_offer(v vendors, o jsonb) returns uuid language plpgsql security definer set search_path = public as $$
declare
  oid uuid := nullif(o->>'id', '')::uuid;
  old offers%rowtype;
  kind text;
  pays app.payment_method[];
  dur integer; disc integer; disc_end date; st integer;
begin
  if v.category_id is null then raise exception 'choose a category first'; end if;
  if btrim(coalesce(o->>'title', '')) = '' or length(o->>'title') > 120 then raise exception 'every service needs a title (up to 120 characters)'; end if;
  if coalesce(o->>'priceMinor', '') !~ '^[0-9]{1,9}$' then raise exception 'invalid price'; end if;
  select coalesce(array_agg(x::app.payment_method), '{}') into pays from jsonb_array_elements_text(coalesce(o->'paymentMethods', '[]'::jsonb)) x;
  if cardinality(pays) = 0 then raise exception 'choose at least one payment method'; end if;
  if coalesce(o->>'discountPriceMinor', '') <> '' and (o->>'discountPriceMinor') !~ '^[0-9]{1,9}$' then raise exception 'invalid discount price'; end if;
  disc := nullif(o->>'discountPriceMinor', '')::integer;
  if disc is not null and disc >= (o->>'priceMinor')::integer then raise exception 'the discount price must be below the normal price'; end if;
  if coalesce(o->>'discountEndsOn', '') <> '' then
    if disc is null then raise exception 'a discount end date needs a discount price'; end if;
    if (o->>'discountEndsOn') !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' then raise exception 'invalid discount end date'; end if;
    disc_end := (o->>'discountEndsOn')::date;
  end if;
  if coalesce(o->>'stock', '') <> '' and (o->>'stock') !~ '^[0-9]{1,9}$' then raise exception 'stock cannot be negative'; end if;
  st := nullif(o->>'stock', '')::integer;

  if oid is not null then
    select * into old from offers where id = oid and vendor_id = v.id and removed_at is null for update;
    if not found then raise exception 'unknown offer'; end if;
  end if;
  kind := coalesce(nullif(o->>'type', ''), old.type::text, 'service');
  if kind not in ('service', 'product') then raise exception 'unknown item type'; end if;
  dur := case when kind = 'product' then null else nullif(o->>'durationMinutes', '')::integer end;

  if oid is not null then
    update offers set type = kind::app.offer_type, title = btrim(o->>'title'), price_minor = (o->>'priceMinor')::integer,
      discount_price_minor = disc, discount_ends_on = disc_end,
      price_is_from = coalesce((o->>'priceIsFrom')::boolean, false), duration_minutes = dur,
      service_location = (o->>'serviceLocation')::app.service_location, payment_methods = pays,
      active = coalesce((o->>'active')::boolean, true), category_id = v.category_id,
      -- Orders lower the stock, so it changes here only when the vendor typed a new number (the key is sent).
      stock = case when o ? 'stock' then st else stock end
    where id = oid;
  else
    if (select count(*) from offers where vendor_id = v.id and removed_at is null) >= 200 then raise exception 'too many offers'; end if;
    insert into offers (franchise_id, vendor_id, category_id, type, title, price_minor, discount_price_minor, discount_ends_on, price_is_from,
                        duration_minutes, service_location, payment_methods, active, stock)
    values (v.franchise_id, v.id, v.category_id, kind::app.offer_type, btrim(o->>'title'), (o->>'priceMinor')::integer, disc, disc_end,
            coalesce((o->>'priceIsFrom')::boolean, false), dur, (o->>'serviceLocation')::app.service_location, pays,
            coalesce((o->>'active')::boolean, true), st)
    returning id into oid;
  end if;
  return oid;
end $$;
revoke all on function app.write_offer(vendors, jsonb) from public, anon, authenticated;

-- One service or product of the signed-in vendor. Resolves to its id.
create function public.save_offer(p_offer jsonb) returns uuid language plpgsql security definer set search_path = public as $$
declare v vendors%rowtype;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into v from vendors where id = auth.uid();
  if not found then raise exception 'only vendors can save a shop'; end if;
  return app.write_offer(v, p_offer);
end $$;

-- Taken off the shop for good. The row stays because old orders point to it.
create function public.remove_offer(p_offer uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  update offers set active = false, removed_at = now() where id = p_offer and vendor_id = auth.uid() and removed_at is null;
  if not found then raise exception 'unknown offer'; end if;
end $$;

-- Shop front: the section and the "Available today" switch, without touching the stock.
create function public.set_offer_section(p_offer uuid, p_section uuid, p_available boolean) returns void language plpgsql security definer set search_path = public as $$
begin
  if p_section is not null and not exists (select 1 from shop_sections where id = p_section and vendor_id = auth.uid()) then raise exception 'section not found'; end if;
  update offers set section_id = p_section, available = coalesce(p_available, true) where id = p_offer and vendor_id = auth.uid() and removed_at is null;
  if not found then raise exception 'offer not found'; end if;
end $$;

revoke all on function public.save_offer(jsonb), public.remove_offer(uuid), public.set_offer_section(uuid, uuid, boolean) from public, anon;
grant execute on function public.save_offer(jsonb), public.remove_offer(uuid), public.set_offer_section(uuid, uuid, boolean) to authenticated;

-- Same as 0073, but items go through app.write_offer, and are left alone when the app does not send them.
create or replace function public.save_vendor_shop(p_shop jsonb) returns jsonb language plpgsql security definer set search_path = public as $$
declare
  caller uuid := auth.uid();
  me profiles%rowtype;
  cat uuid := nullif(p_shop->>'categoryId', '')::uuid;
  sched jsonb := coalesce(p_shop->'schedule', '[]'::jsonb);
  offs jsonb := coalesce(p_shop->'offers', '[]'::jsonb);
  slot jsonb; o jsonb;
  kept uuid[] := '{}';
  v vendors%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if not found or me.role <> 'vendor' then raise exception 'only vendors can save a shop'; end if;
  if me.franchise_id is null then raise exception 'your account is not linked to a franchise yet'; end if;
  if jsonb_typeof(sched) <> 'array' or jsonb_typeof(offs) <> 'array' then raise exception 'invalid shop data'; end if;
  if jsonb_array_length(offs) > 200 then raise exception 'too many offers'; end if;
  if cat is not null and not exists (select 1 from categories where id = cat and active) then raise exception 'unknown category'; end if;
  if jsonb_array_length(offs) > 0 and cat is null then raise exception 'choose a category first'; end if;

  for slot in select * from jsonb_array_elements(sched) loop
    if (slot->>'weekday') !~ '^[0-6]$'
       or (slot->>'start') !~ '^([01][0-9]|2[0-3]):[0-5][0-9]$'
       or (slot->>'end') !~ '^([01][0-9]|2[0-3]):[0-5][0-9]$'
       or (slot->>'start') >= (slot->>'end') then
      raise exception 'invalid weekly hours';
    end if;
  end loop;

  insert into vendors (id, franchise_id, shop_name, category_id, lat, lng, schedule, published)
  values (caller, me.franchise_id, btrim(coalesce(p_shop->>'shopName', '')), cat,
          nullif(p_shop->>'lat', '')::double precision, nullif(p_shop->>'lng', '')::double precision, sched, true)
  on conflict (id) do update set
    shop_name = excluded.shop_name, category_id = excluded.category_id,
    lat = excluded.lat, lng = excluded.lng, schedule = excluded.schedule, published = true;

  select * into v from vendors where id = caller;
  if p_shop ? 'offers' then
    for o in select * from jsonb_array_elements(offs) loop
      kept := kept || app.write_offer(v, o);
    end loop;
    update offers set active = false, removed_at = now() where vendor_id = caller and removed_at is null and not (id = any(kept));
  elsif cat is not null then
    -- The app now saves each item on its own (save_offer), so this call leaves the items alone; they only follow the shop's category.
    update offers set category_id = cat where vendor_id = caller and removed_at is null and category_id <> cat;
  end if;
  return jsonb_build_object('offerIds', to_jsonb(kept));
end $$;

-- Same as 0073, except that products use no booking time.
create or replace function public.place_order(
  p_vendor uuid, p_items jsonb, p_start timestamptz, p_payment app.payment_method,
  p_lat double precision default null, p_lng double precision default null,
  p_fulfilment app.fulfilment default 'at_my_place', p_coupon text default null
) returns uuid language plpgsql security definer set search_path = public as $$
declare
  caller uuid := auth.uid();
  me profiles%rowtype; v vendors%rowtype; fr franchises%rowtype; off offers%rowtype; cp vendor_coupons%rowtype;
  item jsonb; qty integer; total integer := 0; minutes integer := 0; discount integer := 0;
  ends timestamptz; new_id uuid; conv uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.role <> 'customer' then raise exception 'only customers can place orders'; end if;
  select * into v from vendors where id = p_vendor;
  if v.id is null or not v.approved or not v.published then raise exception 'this provider is not available'; end if;
  if v.franchise_id is distinct from me.franchise_id then raise exception 'this provider is not in your area'; end if;
  if p_items is null or jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 or jsonb_array_length(p_items) > 20 then
    raise exception 'choose at least one service';
  end if;
  if (p_lat is null) <> (p_lng is null) or p_lat not between -90 and 90 or p_lng not between -180 and 180 then
    raise exception 'invalid location';
  end if;
  if p_fulfilment = 'pickup' and coalesce(btrim(v.address), '') = '' then raise exception 'pickup is not available at this shop'; end if;

  for item in select * from jsonb_array_elements(p_items) loop
    qty := (item->>'quantity')::integer;
    if qty is null or qty < 1 or qty > 99 then raise exception 'invalid quantity'; end if;
    select * into off from offers where id = (item->>'offer_id')::uuid and vendor_id = p_vendor and active for update;
    if off.id is null then raise exception 'service not found'; end if;
    if not off.available then raise exception 'this item is not available today'; end if;
    if off.stock is not null then
      if off.stock < qty then raise exception 'not enough stock'; end if;
      update offers set stock = stock - qty where id = off.id;
    end if;
    total := total + app.effective_price(off) * qty;
    -- Only services use the vendor's time; a product has no duration.
    if off.type <> 'product' then minutes := minutes + coalesce(off.duration_minutes, 60) * qty; end if;
  end loop;

  if p_coupon is not null and btrim(p_coupon) <> '' then
    select * into cp from vendor_coupons where vendor_id = p_vendor and code = upper(btrim(p_coupon)) for update;
    if cp.id is null or not cp.active or (cp.expires_at is not null and cp.expires_at < now())
       or (cp.max_uses is not null and cp.used_count >= cp.max_uses) or total < cp.min_total_minor then
      raise exception 'this coupon cannot be used';
    end if;
    discount := least(total, case when cp.percent_off is not null then (total * cp.percent_off) / 100 else cp.amount_off_minor end);
    update vendor_coupons set used_count = used_count + 1 where id = cp.id;
  end if;

  if p_start is not null then
    if minutes = 0 then raise exception 'an order with only products has no time slot'; end if;
    if p_start <= now() then raise exception 'choose a time in the future'; end if;
    ends := p_start + make_interval(mins => minutes);
    if not app.slot_in_schedule(p_vendor, p_start, ends) then
      if (p_start at time zone (select timezone from franchises where id = v.franchise_id))::date <> (ends at time zone (select timezone from franchises where id = v.franchise_id))::date then
        raise exception 'a booking must finish on the same day';
      end if;
      raise exception 'the provider is not working at that time';
    end if;
  end if;

  insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, payment_method, booked_start, booked_end, rounded_lat, rounded_lng, fulfilment, coupon_code, discount_minor)
  values (v.franchise_id, caller, p_vendor, total - discount, p_payment, p_start, ends,
          case when p_lat is null then null else round(p_lat::numeric, 2)::double precision end,
          case when p_lng is null then null else round(p_lng::numeric, 2)::double precision end,
          p_fulfilment, case when discount > 0 or cp.id is not null then cp.code end, discount)
  returning id into new_id;

  for item in select * from jsonb_array_elements(p_items) loop
    select * into off from offers where id = (item->>'offer_id')::uuid and vendor_id = p_vendor and active;
    insert into order_items (order_id, franchise_id, offer_id, title, price_minor, normal_price_minor, quantity)
    values (new_id, v.franchise_id, off.id, off.title, app.effective_price(off), off.price_minor, (item->>'quantity')::integer);
  end loop;

  if p_lat is not null then
    insert into order_private_location (order_id, lat, lng) values (new_id, p_lat, p_lng);
  end if;

  select c.id into conv from conversations c
  where c.order_id is null
    and exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = caller)
    and exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = p_vendor)
  order by c.id limit 1;
  if conv is null then
    insert into conversations (franchise_id, order_id) values (v.franchise_id, new_id) returning id into conv;
    insert into conversation_members (conversation_id, user_id) values (conv, caller), (conv, p_vendor);
  else
    update conversations set order_id = new_id where id = conv;
  end if;
  return new_id;
end $$;

-- Same as 0073, plus the type of each item.
create or replace function public.public_shop(p_vendor uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare v vendors%rowtype; r jsonb; hide boolean;
begin
  select * into v from vendors where id = p_vendor and approved and published;
  if v.id is null then return null; end if;
  select coalesce(c.privacy_level = 'private', false) into hide from categories c where c.id = v.category_id;
  select jsonb_build_object(
    'id', v.id, 'shop_name', v.shop_name, 'description', case when hide then null else v.description end, 'address', case when hide then null else v.address end,
    'comes_to_you', v.comes_to_you, 'verified', v.verified, 'founding', v.founding_at is not null, 'theme_color', public.shop_theme(v.id),
    'online', v.online, 'schedule', v.schedule, 'profile_photo_path', v.profile_photo_path, 'logo_path', v.logo_path, 'banner_path', v.banner_path,
    'rating', (select jsonb_build_object('average', s.rating_average, 'count', s.review_count) from vendor_rating_stats s where s.vendor_id = v.id),
    'sections', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'title', s.title) order by s.sort, s.created_at) from shop_sections s where s.vendor_id = v.id), '[]'::jsonb),
    'offers', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'type', o.type, 'title', o.title, 'price_minor', o.price_minor, 'section_id', o.section_id,
                'discount_price_minor', case when app.discount_live(o) then o.discount_price_minor end,
                'discount_ends_on', case when app.discount_live(o) then o.discount_ends_on end,
                'discount_percent', case when app.discount_live(o) and o.price_minor > 0 then round((o.price_minor - o.discount_price_minor) * 100.0 / o.price_minor)::integer end,
                'sold_out', (not o.available) or (o.stock is not null and o.stock = 0)) order by o.title) from offers o where o.vendor_id = v.id and o.active), '[]'::jsonb)
  ) into r;
  return r;
end $$;
''')

p.replace_once('CLAUDE.md',
'''  Packages: tokens, types, ui, discovery, vendor-core, supabase, db-tests. SQL: supabase/migrations.
- ~/Desktop/lelelolo-customer, -vendor, -driver are unused placeholders (pointer files only).
- GitHub: https://github.com/cygnusorbit/lelelolo  ·  Dev test site: coming soon.
''',
'''  Packages: tokens, types, ui, discovery, vendor-core, supabase, db-tests. SQL: supabase/migrations.
- ~/Desktop/lelelolo-customer, -vendor, -driver, -store are unused placeholders (pointer files only). The Kitchen / BackStore app goes in apps/store when it is built.
- GitHub: https://github.com/cygnusorbit/lelelolo  ·  Dev test site: coming soon.
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useMemo, useState } from 'react';
import { Image, Modal, Share, Text, View } from 'react-native';
''',
'''import { useLocalSearchParams, useRouter } from 'expo-router';
import { Fragment, useEffect, useMemo, useState } from 'react';
import { Image, Modal, Share, Text, View } from 'react-native';
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''import {
  bookableStarts, bookingDurationMinutes, formatMoney, formatDay, formatLocalTime, paymentLabel, upcomingDays, utcOffsetMinutes,
  localMidnightMs, fulfilLabel, fulfilments, isUuid, sortBySection, type Fulfilment, type OfferFront, type SectionView, type TimeRange,
''',
'''import {
  bookableStarts, bookingDurationMinutes, DEFAULT_DURATION_MINUTES, formatMoney, itemTypes, formatDay, formatLocalTime, paymentLabel, upcomingDays, utcOffsetMinutes,
  localMidnightMs, fulfilLabel, fulfilments, isUuid, sortBySection, type Fulfilment, type OfferFront, type SectionView, type TimeRange,
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''  const chosen = (offers ?? []).filter((o) => (qty[o.id] ?? 0) > 0);
  const durationMinutes = bookingDurationMinutes(chosen.map((o) => ({ durationMinutes: o.durationMinutes, quantity: qty[o.id] ?? 0 })));
  const total = chosen.reduce((sum, o) => sum + o.payMinor * (qty[o.id] ?? 0), 0);
''',
'''  const chosen = (offers ?? []).filter((o) => (qty[o.id] ?? 0) > 0);
  const durationMinutes = bookingDurationMinutes(chosen.map((o) => ({ type: o.type, durationMinutes: o.durationMinutes, quantity: qty[o.id] ?? 0 })));
  const total = chosen.reduce((sum, o) => sum + o.payMinor * (qty[o.id] ?? 0), 0);
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''  const startStillValid = startMs !== null && starts.includes(startMs);

  const setQuantity = (id: string, next: number) => { setQty((q) => ({ ...q, [id]: Math.max(0, Math.min(99, next)) })); setStartMs(null); };
  const canPlace = live && chosen.length > 0 && (!scheduled || startStillValid) && !placing;

''',
'''  const startStillValid = startMs !== null && starts.includes(startMs);
  // Only services take the vendor's time: an order with only products has no time slot, and is picked up or delivered.
  const needsTime = durationMinutes > 0;
  const booked = scheduled && needsTime;
  const ways: readonly Fulfilment[] = needsTime ? fulfilments : fulfilments.filter((f) => f !== 'at_my_place');
  const way = ways.includes(fulfilment) ? fulfilment : 'delivery';
  const priceLine = (o: OfferFront) => (o.type === 'product' ? formatMoney(o.payMinor) : t('c.place.priceDuration', { price: formatMoney(o.payMinor), minutes: o.durationMinutes ?? DEFAULT_DURATION_MINUTES }));

  const setQuantity = (id: string, next: number) => { setQty((q) => ({ ...q, [id]: Math.max(0, Math.min(99, next)) })); setStartMs(null); };
  const canPlace = live && chosen.length > 0 && (!booked || startStillValid) && !placing;

''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''      items: chosen.map((o) => ({ offerId: o.id, quantity: qty[o.id] ?? 1 })),
      startMs: scheduled ? startMs : null,
      paymentMethod: paymentChoice,
      fulfilment,
      coupon: coupon.trim() === '' ? null : coupon.trim(),
''',
'''      items: chosen.map((o) => ({ offerId: o.id, quantity: qty[o.id] ?? 1 })),
      startMs: booked ? startMs : null,
      paymentMethod: paymentChoice,
      fulfilment: way,
      coupon: coupon.trim() === '' ? null : coupon.trim(),
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''            {popularCards.map((o) => (
              <PictureCard key={o.id} uri={o.photoPath ? apis.shopFront.imageUrl(o.photoPath) : null} title={o.title} line={t('c.place.priceDuration', { price: formatMoney(o.payMinor), minutes: o.durationMinutes ?? 60 })} tag={t('shop.mostPopular')} onPress={o.soldOut ? undefined : () => setQuantity(o.id, (qty[o.id] ?? 0) + 1)} />
            ))}
''',
'''            {popularCards.map((o) => (
              <PictureCard key={o.id} uri={o.photoPath ? apis.shopFront.imageUrl(o.photoPath) : null} title={o.title} line={priceLine(o)} tag={t('shop.mostPopular')} onPress={o.soldOut ? undefined : () => setQuantity(o.id, (qty[o.id] ?? 0) + 1)} />
            ))}
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''
      {offers && offers.length > 0 ? heading(t('c.place.chooseServices')) : null}
      {shown.map((o, i) => (
        <Card key={o.id}>
          {apis && o.photoPath ? <Image accessibilityIgnoresInvertColors source={{ uri: apis.shopFront.imageUrl(o.photoPath) }} style={{ width: '100%', aspectRatio: 4 / 3, borderRadius: radius.md, backgroundColor: colors.border }} /> : null}
          {sections.find((s) => s.id === o.sectionId) && (i === 0 || shown[i - 1]?.sectionId !== o.sectionId) ? <Text style={{ ...nativeText.caption }}>{sections.find((s) => s.id === o.sectionId)?.title}</Text> : null}
          {popular.has(o.id) ? <Text style={{ ...nativeText.label, color: colors.primaryInk }}>{t('shop.mostPopular')}</Text> : null}
          <TranslatedText style={{ ...nativeText.h2 }} text={o.title} />
          {o.soldOut ? <Text style={{ ...nativeText.error }}>{t('shop.soldOut')}</Text> : o.stock !== null && o.stock <= 5 ? <Text style={{ ...nativeText.caption, color: colors.warning }}>{t('shop.left', { n: o.stock })}</Text> : null}
          <Text style={{ ...nativeText.bodyMuted }}>{t('c.place.priceDuration', { price: formatMoney(o.payMinor), minutes: o.durationMinutes ?? 60 })}</Text>
          {o.payMinor < o.priceMinor ? <PriceTag normal={formatMoney(o.priceMinor)} percent={o.discountPercent} /> : null}
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
            <View style={{ width: spacing.xxl * 2 }}><Button label="−" variant="secondary" onPress={() => setQuantity(o.id, (qty[o.id] ?? 0) - 1)} /></View>
            <Text accessibilityLabel={t('c.place.quantity', { n: qty[o.id] ?? 0 })} style={{ ...nativeText.h2, minWidth: spacing.xl, textAlign: 'center' }}>{qty[o.id] ?? 0}</Text>
            <View style={{ width: spacing.xxl * 2 }}><Button label="+" variant="secondary" disabled={o.soldOut} onPress={() => setQuantity(o.id, (qty[o.id] ?? 0) + 1)} /></View>
          </View>
        </Card>
      ))}

''',
'''
      {itemTypes.map((type) => {
        const items = shown.filter((o) => o.type === type);
        if (items.length === 0) return null;
        return (
          <Fragment key={type}>
            {heading(t(type === 'product' ? 'f.typeProducts' : 'f.typeServices'))}
            {items.map((o, i) => (
              <Card key={o.id}>
                {apis && o.photoPath ? <Image accessibilityIgnoresInvertColors source={{ uri: apis.shopFront.imageUrl(o.photoPath) }} style={{ width: '100%', aspectRatio: 4 / 3, borderRadius: radius.md, backgroundColor: colors.border }} /> : null}
                {sections.find((s) => s.id === o.sectionId) && (i === 0 || items[i - 1]?.sectionId !== o.sectionId) ? <Text style={{ ...nativeText.caption }}>{sections.find((s) => s.id === o.sectionId)?.title}</Text> : null}
                {popular.has(o.id) ? <Text style={{ ...nativeText.label, color: colors.primaryInk }}>{t('shop.mostPopular')}</Text> : null}
                <TranslatedText style={{ ...nativeText.h2 }} text={o.title} />
                {o.soldOut ? <Text style={{ ...nativeText.error }}>{t('shop.soldOut')}</Text> : o.stock !== null && o.stock <= 5 ? <Text style={{ ...nativeText.caption, color: colors.warning }}>{t('shop.left', { n: o.stock })}</Text> : null}
                <Text style={{ ...nativeText.bodyMuted }}>{priceLine(o)}</Text>
                {o.payMinor < o.priceMinor ? <PriceTag normal={formatMoney(o.priceMinor)} percent={o.discountPercent} /> : null}
                <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
                  <View style={{ width: spacing.xxl * 2 }}><Button label="−" variant="secondary" onPress={() => setQuantity(o.id, (qty[o.id] ?? 0) - 1)} /></View>
                  <Text accessibilityLabel={t('c.place.quantity', { n: qty[o.id] ?? 0 })} style={{ ...nativeText.h2, minWidth: spacing.xl, textAlign: 'center' }}>{qty[o.id] ?? 0}</Text>
                  <View style={{ width: spacing.xxl * 2 }}><Button label="+" variant="secondary" disabled={o.soldOut} onPress={() => setQuantity(o.id, (qty[o.id] ?? 0) + 1)} /></View>
                </View>
              </Card>
            ))}
          </Fragment>
        );
      })}

''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''        <>
          {heading(t('c.place.when'))}
          <ToggleSwitch label={t('c.place.bookSlot')} value={scheduled} onValueChange={(v) => { setScheduled(v); setStartMs(null); }} />
          {scheduled ? (
            <>
''',
'''        <>
          {needsTime ? heading(t('c.place.when')) : null}
          {needsTime ? <ToggleSwitch label={t('c.place.bookSlot')} value={scheduled} onValueChange={(v) => { setScheduled(v); setStartMs(null); }} /> : null}
          {!needsTime ? null : scheduled ? (
            <>
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {fulfilments.map((f) => <Chip key={f} label={fulfilLabel[f]} selected={f === fulfilment} onPress={() => setFulfilment(f)} />)}
          </View>
''',
'''          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {ways.map((f) => <Chip key={f} label={fulfilLabel[f]} selected={f === way} onPress={() => setFulfilment(f)} />)}
          </View>
''')

p.replace_once('apps/vendor/app/(tabs)/account.tsx',
'''        <MenuRow icon="shield-checkmark-outline" label={t('doc.title')} onPress={() => router.push('/documents')} />
        <MenuRow icon="pricetags-outline" label={t('vh.services')} onPress={() => router.push('/catalog')} />
        <MenuRow icon="time-outline" label={t('vh.hours')} onPress={() => router.push('/schedule')} />
''',
'''        <MenuRow icon="shield-checkmark-outline" label={t('doc.title')} onPress={() => router.push('/documents')} />
        <MenuRow icon="construct-outline" label={t('vh.services')} onPress={() => router.push('/services')} />
        <MenuRow icon="pricetags-outline" label={t('vh.products')} onPress={() => router.push('/products')} />
        <MenuRow icon="time-outline" label={t('vh.hours')} onPress={() => router.push('/schedule')} />
''')

p.replace_once('apps/vendor/app/(tabs)/index.tsx',
'''
const FIX_ROUTE: Readonly<Record<PublishBlocker, '/profile' | '/catalog' | '/schedule'>> = {
  shop_name: '/profile', category: '/profile', profile_photo: '/profile', location: '/profile', offer: '/catalog', payment_method: '/catalog', schedule: '/schedule',
};
''',
'''
const FIX_ROUTE: Readonly<Record<PublishBlocker, '/profile' | '/services' | '/schedule'>> = {
  shop_name: '/profile', category: '/profile', profile_photo: '/profile', location: '/profile', offer: '/services', payment_method: '/services', schedule: '/schedule',
};
''')

p.replace_once('apps/vendor/app/_layout.tsx',
'''          <Stack.Screen name="profile" options={{ title: t('vh.shopProfile') }} />
          <Stack.Screen name="catalog" options={{ title: t('vh.services') }} />
          <Stack.Screen name="schedule" options={{ title: t('vh.hours') }} />
''',
'''          <Stack.Screen name="profile" options={{ title: t('vh.shopProfile') }} />
          <Stack.Screen name="services" options={{ title: t('vh.services') }} />
          <Stack.Screen name="products" options={{ title: t('vh.products') }} />
          <Stack.Screen name="schedule" options={{ title: t('vh.hours') }} />
''')

p.replace_once('apps/vendor/app/shopfront.tsx',
'''
/** One offer: its section, how many are left, and the "available today" switch. */
const ItemEditor = ({ offer, sections, onSave }: { offer: OfferFront; sections: SectionView[]; onSave: (sectionId: string | null, stock: number | null, available: boolean) => Promise<string | null> }) => {
  const t = useT();
  const [sectionId, setSectionId] = useState<string | null>(offer.sectionId);
  const [stock, setStock] = useState(offer.stock === null ? '' : String(offer.stock));
  const [available, setAvailable] = useState(offer.available);
''',
'''
/** One service or product: its section and the "available today" switch. Stock is changed on the Products screen. */
const ItemEditor = ({ offer, sections, onSave }: { offer: OfferFront; sections: SectionView[]; onSave: (sectionId: string | null, available: boolean) => Promise<string | null> }) => {
  const t = useT();
  const [sectionId, setSectionId] = useState<string | null>(offer.sectionId);
  const [available, setAvailable] = useState(offer.available);
''')

p.replace_once('apps/vendor/app/shopfront.tsx',
'''  const save = async () => {
    const n = stock.trim() === '' ? null : Number(stock);
    if (n !== null && (!Number.isInteger(n) || n < 0)) { setMessage({ text: t('shop.stock.hint'), bad: true }); return; }
    const problem = await onSave(sectionId, n, available);
    setMessage(problem ? { text: problem, bad: true } : { text: t('shop.saved'), bad: false });
''',
'''  const save = async () => {
    const problem = await onSave(sectionId, available);
    setMessage(problem ? { text: problem, bad: true } : { text: t('shop.saved'), bad: false });
''')

p.replace_once('apps/vendor/app/shopfront.tsx',
'''      </View>
      <TextField kind="integer" label={t('shop.stock')} value={stock} onChangeText={setStock} keyboardType="number-pad" placeholder={t('shop.stock.hint')} maxLength={5} />
      <ToggleSwitch label={t('shop.available')} value={available} onValueChange={setAvailable} />
''',
'''      </View>
      <ToggleSwitch label={t('shop.available')} value={available} onValueChange={setAvailable} />
''')

p.replace_once('apps/vendor/app/shopfront.tsx',
'''      {ordered.map((o) => (
        <ItemEditor key={`${o.id}-${o.sectionId}-${o.stock}-${o.available}`} offer={o} sections={sections}
          onSave={async (sectionId, stock, available) => { const r = await apis.shopFront.setOfferFront(o.id, sectionId, stock, available); if (r.ok) await load(); return r.ok ? null : r.message; }} />
      ))}
''',
'''      {ordered.map((o) => (
        <ItemEditor key={`${o.id}-${o.sectionId}-${o.available}`} offer={o} sections={sections}
          onSave={async (sectionId, available) => { const r = await apis.shopFront.setOfferSection(o.id, sectionId, available); if (r.ok) await load(); return r.ok ? null : r.message; }} />
      ))}
''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''import { shopPayload } from '@lelelolo/supabase';
import { isBlankShop, type VendorAction, type VendorState } from '@lelelolo/vendor-core';
import { useApis, useAuth } from './AuthProvider';
''',
'''import { shopPayload } from '@lelelolo/supabase';
import { isBlankShop, type OfferDraft, type VendorAction, type VendorState } from '@lelelolo/vendor-core';
import { useApis, useAuth } from './AuthProvider';
''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''  setOnline: (online: boolean) => Promise<string | null>;
};

/** What gets saved online, without the server ids (they come back after a save and must not trigger another one). */
const signature = (s: VendorState): string => JSON.stringify({ ...shopPayload(s), offers: shopPayload(s).offers.map((o) => ({ ...o, id: null })) });

/**
 * Keeps the shop on this phone and in Supabase the same. The phone copy is the working draft:
 * - first sign-in on an empty phone adopts the saved shop; otherwise the phone draft is saved online;
 * - edits are saved a moment after the vendor stops typing;
 * - the approval decision and online state are read back every 30 seconds and when the app opens.
 */
''',
'''  setOnline: (online: boolean) => Promise<string | null>;
  /** Saves one service or product straight away (a new one without `before`). Resolves to an error message or null; nothing changes on an error. */
  saveItem: (offer: OfferDraft, before?: OfferDraft) => Promise<string | null>;
  removeItem: (offer: OfferDraft) => Promise<string | null>;
};

/** The shop details that are saved online. Services and products are saved one by one, so they are not part of it. */
const signature = (s: VendorState): string => JSON.stringify(shopPayload(s));
/** Items added before signing in, which the server has not seen yet. */
const drafts = (s: VendorState): readonly OfferDraft[] => s.offers.filter((o) => o.id === undefined);

/**
 * Keeps the shop on this phone and in Supabase the same. The phone copy of the shop details is the working draft:
 * - first sign-in on an empty phone adopts the saved shop; otherwise the phone draft is saved online;
 * - edits are saved a moment after the vendor stops typing;
 * - services and products are saved one at a time, and the server's list wins: an item changed somewhere else is never undone by this phone;
 * - the approval decision, online state and items are read back every 30 seconds and when the app opens.
 */
''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''  const inFlight = useRef<Promise<string | null> | null>(null);
  const stateRef = useRef(state);
''',
'''  const inFlight = useRef<Promise<string | null> | null>(null);
  const itemChanges = useRef(0); // counts item saves, so a list read before a save never overwrites it
  const stateRef = useRef(state);
''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''      const sig = signature(s);
      if (sig === lastSaved.current) return null;
      setSaving(true);
      const r = await apis.shop.saveShop(s);
      setSaving(false);
      if (!r.ok) return r.message;
      lastSaved.current = sig;
      dispatch({ type: 'offers_saved', ids: r.data });
      return null;
    };
    inFlight.current = run();
''',
'''      const sig = signature(s);
      if (sig !== lastSaved.current) {
        const r = await apis.shop.saveShop(s);
        if (!r.ok) return r.message;
        lastSaved.current = sig;
      }
      for (const draft of drafts(s)) {
        itemChanges.current += 1;
        const r = await apis.shop.saveOffer(draft);
        if (!r.ok) return r.message;
        dispatch({ type: 'change_offer', before: draft, offer: { ...draft, id: r.data } });
      }
      return null;
    };
    if (signature(stateRef.current) === lastSaved.current && drafts(stateRef.current).length === 0) return null;
    setSaving(true);
    inFlight.current = run();
''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''    inFlight.current = null;
    return result;
''',
'''    inFlight.current = null;
    setSaving(false);
    return result;
''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''        lastSaved.current = signature(stateRef.current); // nothing entered anywhere yet
      } // else: the phone draft differs from the server and is saved by the autosave below
      initialised.current = userId;
      setMessage(null);
    })();
    return () => { alive = false; };
  }, [enabled, ready, apis, userId, dispatch]);

''',
'''        lastSaved.current = signature(stateRef.current); // nothing entered anywhere yet
      } else if (server !== null) {
        dispatch({ type: 'offers_loaded', offers: server.offers });
      } // the phone's own shop details are saved by the autosave below
      initialised.current = userId;
      setMessage(drafts(stateRef.current).length > 0 ? await pushShop() : null);
    })();
    return () => { alive = false; };
  }, [enabled, ready, apis, userId, dispatch, pushShop]);

''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''        if (r.data.approval !== cur.approval || r.data.online !== cur.online) dispatch({ type: 'server_status', ...r.data });
      });
''',
'''        if (r.data.approval !== cur.approval || r.data.online !== cur.online) dispatch({ type: 'server_status', ...r.data });
      });
      const seen = itemChanges.current;
      void apis.shop.loadOffers(userId).then((r) => {
        if (r.ok && seen === itemChanges.current) dispatch({ type: 'offers_loaded', offers: r.data });
      });
''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''
  return { enabled, saving, message, submit, setOnline };
};
''',
'''
  const saveItem = useCallback(async (offer: OfferDraft, before?: OfferDraft): Promise<string | null> => {
    const keep = (saved: OfferDraft) => dispatch(before ? { type: 'change_offer', before, offer: saved } : { type: 'add_offer', offer: saved });
    // Not signed in, or a draft the server has not seen: it stays on the phone and goes up with the next save.
    if (!enabled || !apis || !userId || (before && before.id === undefined)) { keep(offer); return null; }
    if (initialised.current !== userId) return translate('shop.stillLoading');
    const shopError = await pushShop(); // the item needs the shop's category to be saved first
    if (shopError) return shopError;
    itemChanges.current += 1;
    const r = await apis.shop.saveOffer(offer, before);
    itemChanges.current += 1;
    if (!r.ok) return r.message;
    keep({ ...offer, id: r.data });
    return null;
  }, [enabled, apis, userId, dispatch, pushShop]);

  const removeItem = useCallback(async (offer: OfferDraft): Promise<string | null> => {
    if (enabled && apis && offer.id !== undefined) {
      itemChanges.current += 1;
      const r = await apis.shop.removeOffer(offer.id);
      itemChanges.current += 1;
      if (!r.ok) return r.message;
    }
    dispatch({ type: 'remove_offer', offer });
    return null;
  }, [enabled, apis, dispatch]);

  return { enabled, saving, message, submit, setOnline, saveItem, removeItem };
};
''')

p.replace_once('apps/vendor/src/state/VendorProvider.tsx',
'''import { initialVendorState, vendorReducer, type VendorAction, type VendorState } from '@lelelolo/vendor-core';
import { useShopSync, type ShopSync } from './ShopSync';
''',
'''import { initialVendorState, vendorReducer, type VendorAction, type VendorState } from '@lelelolo/vendor-core';
import { toItemType } from '@lelelolo/types';
import { useShopSync, type ShopSync } from './ShopSync';
''')

p.replace_once('apps/vendor/src/state/VendorProvider.tsx',
'''      .then((raw) => {
        if (raw) dispatch({ type: 'hydrate', state: { ...(JSON.parse(raw) as VendorState), lastActiveAtMs: Date.now(), notice: null } });
      })
''',
'''      .then((raw) => {
        if (!raw) return;
        const saved = JSON.parse(raw) as VendorState;
        // A draft kept by an older version has no type yet.
        dispatch({ type: 'hydrate', state: { ...saved, offers: saved.offers.map((o) => ({ ...o, type: toItemType(o.type) })), lastActiveAtMs: Date.now(), notice: null } });
      })
''')

p.replace_once('apps/web/src/app/shop/[id]/page.tsx',
'''import { useParams } from 'next/navigation';
import { PublicShopSchema, formatMoney, type PublicShop } from '@lelelolo/types';
import { getClient } from '../../../lib/supabase';
''',
'''import { useParams } from 'next/navigation';
import { PublicShopSchema, formatMoney, itemTypes, toItemType, type ItemType, type PublicShop } from '@lelelolo/types';
import { getClient } from '../../../lib/supabase';
''')

p.replace_once('apps/web/src/app/shop/[id]/page.tsx',
'''const imageUrl = (path: string): string => getClient()?.storage.from('vendor-photos').getPublicUrl(path).data.publicUrl ?? '';
const DAY = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
''',
'''const imageUrl = (path: string): string => getClient()?.storage.from('vendor-photos').getPublicUrl(path).data.publicUrl ?? '';
const PART: Readonly<Record<ItemType, string>> = { service: 'Services', product: 'Products' };
const DAY = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
''')

p.replace_once('apps/web/src/app/shop/[id]/page.tsx',
'''
  const groups = [...shop.sections.map((s) => ({ key: s.id, title: s.title, items: shop.offers.filter((o) => o.section_id === s.id) })),
    { key: 'other', title: shop.sections.length > 0 ? 'Other' : 'Services and products', items: shop.offers.filter((o) => !shop.sections.some((s) => s.id === o.section_id)) }].filter((g) => g.items.length > 0);
  return (
''',
'''
  // Services and Products are two separate parts; the shop's own sections group the items inside each.
  const parts = itemTypes.map((type) => {
    const items = shop.offers.filter((o) => toItemType(o.type) === type);
    const groups = [...shop.sections.map((s) => ({ key: s.id, title: s.title, items: items.filter((o) => o.section_id === s.id) })),
      { key: 'other', title: shop.sections.length > 0 ? 'Other' : '', items: items.filter((o) => !shop.sections.some((s) => s.id === o.section_id)) }].filter((g) => g.items.length > 0);
    return { type, groups };
  }).filter((p) => p.groups.length > 0);
  return (
''')

p.replace_once('apps/web/src/app/shop/[id]/page.tsx',
'''      <Muted>{shop.comes_to_you ? 'Comes to you.' : 'Visit the shop.'}{shop.address ? ` Address: ${shop.address}` : ''}</Muted>
      {groups.map((g) => (
        <Card key={g.key}>
          <H2>{g.title}</H2>
          {g.items.map((o) => <div key={o.id}>{o.title} · {o.discount_price_minor != null ? <><b>{formatMoney(o.discount_price_minor)}</b> <s>{formatMoney(o.price_minor)}</s>{o.discount_percent ? ` -${o.discount_percent}%` : ''}</> : formatMoney(o.price_minor)}{o.sold_out ? ' (sold out)' : ''}</div>)}
        </Card>
''',
'''      <Muted>{shop.comes_to_you ? 'Comes to you.' : 'Visit the shop.'}{shop.address ? ` Address: ${shop.address}` : ''}</Muted>
      {parts.map((p) => (
        <Card key={p.type}>
          <H2>{PART[p.type]}</H2>
          {p.groups.map((g) => (
            <div key={g.key}>
              {g.title ? <Muted>{g.title}</Muted> : null}
              {g.items.map((o) => <div key={o.id}>{o.title} · {o.discount_price_minor != null ? <><b>{formatMoney(o.discount_price_minor)}</b> <s>{formatMoney(o.price_minor)}</s>{o.discount_percent ? ` -${o.discount_percent}%` : ''}</> : formatMoney(o.price_minor)}{o.sold_out ? ' (sold out)' : ''}</div>)}
            </div>
          ))}
        </Card>
''')

p.replace_once('docs/MASTER_PLAN.md',
'''
Status: draft for approval · Last updated 2026-12-16 (Foundation first: Country basics moved into Release 1; free public beta added; who-uses-what, slide toggles, open decisions and build status added; development environment, dependency pins and test results added)

''',
'''
Status: draft for approval · Last updated 2026-12-30 (vendors can be restaurants and supermarkets; Services and Products are separate; Franchise control with Vendor rules; Kitchen / BackStore app; Foundation first: Country basics moved into Release 1; free public beta added; who-uses-what, slide toggles, open decisions and build status added; development environment, dependency pins and test results added)

''')

p.replace_once('docs/MASTER_PLAN.md',
'''|---|---|
| **Master** | Platform owner. Sets categories, fee plans, token types and rates, reward rules, coupons, boosts, contests and affiliate rules. Approves vendors (until franchises exist). Sees everything. |
| **Franchise** | Tenant that owns a territory (map polygon). Recruits, approves and manages its vendors. Sees only its own data. Chooses a White-label or Standard plan. (Lean version in Release 1; advanced tools in Release 5) |
| **Vendor** | A solo freelancer, shop or professional. Has a profile, catalog, weekly schedule, online/offline switch and payment methods. Serves customers themselves or, later, uses platform drivers. |
| **Customer** | Browses without logging in. Logs in to chat, order, book, review, favourite and earn coins. Can post task requests. |
''',
'''|---|---|
| **Master** | Platform owner. Sets categories, fee plans, token types and rates, reward rules, coupons, boosts, contests and affiliate rules. Approves vendors (until franchises exist). Sees everything. Controls every franchise and vendor: sets what each franchise may do (vendor limit, may add vendors, may approve vendors), moves a vendor to another franchise, suspends and restores. The Master's decision always wins (decided 2026-12-30). |
| **Franchise** | Tenant that owns a territory (map polygon). Recruits, approves and manages its vendors: full control of its own vendors' shops, items, prices and hours, and it sets the Vendor rules they work within (decided 2026-12-30). It does not see customer details. Sees only its own data. Chooses a White-label or Standard plan. (Lean version in Release 1; advanced tools in Release 5) |
| **Vendor** | A solo freelancer, shop or professional. A shop can be a restaurant or an online supermarket (decided 2026-12-30). Runs its own shop with its own login, within the franchise's Vendor rules. Has a profile, catalog, weekly schedule, online/offline switch and payment methods. Serves customers themselves or, later, uses platform drivers. |
| **Customer** | Browses without logging in. Logs in to chat, order, book, review, favourite and earn coins. Can post task requests. |
''')

p.replace_once('docs/MASTER_PLAN.md',
'''### Who uses what
Three products in total: the **customer app** and the **vendor app** (both mobile), and one **website**.

''',
'''### Who uses what
Four products in total: the **customer app** and the **vendor app** (both mobile), one **website**, and the **Kitchen / BackStore** app (decided 2026-12-30, not built yet).

''')

p.replace_once('docs/MASTER_PLAN.md',
'''| **Driver** | Vendor app, driver mode | Assigned jobs only, On my way, live location, proof photos |
| **Customer** | Customer app, plus the public web shop pages | Look Around, shops and cart, Request now, booking, tracking, chat, reviews, rewards |
''',
'''| **Driver** | Vendor app, driver mode | Assigned jobs only, On my way, live location, proof photos |
| **Shop staff** (planned) | Kitchen / BackStore app | New orders, preparing, ready, arranging a driver. No earnings, prices or shop settings |
| **Affiliate / Reseller** | Customer app and vendor app (Affiliate program), website affiliate page | Referral code and link, referrals, commission |
| **Customer** | Customer app, plus the public web shop pages | Look Around, shops and cart, Request now, booking, tracking, chat, reviews, rewards |
''')

p.replace_once('docs/MASTER_PLAN.md',
'''| **Show on map**, **All vendors**, **Ordered before** | Look Around: the sheet that picks which vendors the map and list show (All vendors, Favourites, Ordered before); Favourites is the existing name | Interface rule (IMG_5764); same approval |

**Website menu names that already exist and stay as they are** (the plan does not name them): Overview, Beta, Franchises and staff, Territories and plans, Categories, Fee plans, Pro and plans, Billing report, Affiliates, Rewards, Request now and reminders, Safety and help, Invitation campaigns, Theme.

''',
'''| **Show on map**, **All vendors**, **Ordered before** | Look Around: the sheet that picks which vendors the map and list show (All vendors, Favourites, Ordered before); Favourites is the existing name | Interface rule (IMG_5764); same approval |
| **Services**, **Products**, **Stock**, **Edit service**, **Edit product**, **Move to Products** | Vendor app, Account menu: the two item screens; how many of a product are left; the buttons that change an item or turn a service into a product. Customer app and website shop page: the two parts Services and Products | Offer type service or product, with stock (section 6) and "a catalog of services and products" (Release 1); approved 2026-12-30; built in migration 0110 |
| **Kitchen / BackStore**, **New**, **Preparing**, **Ready**, **Manual**, **Auto**, **Shop staff** | The fourth app: "Kitchen" for restaurants, "BackStore" for shops; its order lists; the two ways to arrange a driver; the people who use it | "Vendors of every kind, control levels and Kitchen / BackStore" (section 7); approved 2026-12-30; not built yet |
| **Vendor rules**, **Add vendor**, **Add many vendors**, **Vendor limit**, **May add vendors**, **May approve vendors**, **Move to another franchise**, **Suspend**, **Restore** | Website: what a franchise lets its vendors do; adding vendors; what the Master lets a franchise do; the Master's and franchise's actions on a vendor | Same section; approved 2026-12-30; not built yet |
| **Options**, **Delivery fee**, **Minimum order**, **Upload products** | Vendor app and website: choices on an item, the shop's delivery price and smallest order, adding products from a file | Same section; approved 2026-12-30; not built yet |

**Website menu names that already exist and stay as they are** (the plan does not name them): Overview, Beta, Franchises and staff, Territories and plans, Categories, Fee plans, Pro and plans, Billing report, Affiliates, Rewards, Order rules, Request now and reminders, Safety and help, Invitation campaigns, Theme.

''')

p.replace_once('docs/MASTER_PLAN.md',
'''
### Release 1.1: Paid launch (right after the beta)
''',
'''
### Vendors of every kind, control levels and Kitchen / BackStore (decided 2026-12-30 by the user)
**Build order:** 1 Services and Products, 2 Options, Delivery fee and Minimum order, 3 Kitchen / BackStore with Manual, 4 Auto, 5 Franchise control and Vendor rules, 6 supermarket tools.
- **Services and Products are separate.** Two screens in the vendor app, two parts on the shop page (customer app and website). A product has Stock and no duration, and never uses the vendor's booking time; an order with only products has no time slot. One order can hold both.
- **Restaurants:** Options on an item (size, spice level, extras), a Delivery fee and a Minimum order. **Supermarkets:** Upload products from a file, search inside the shop, and higher limits (today 200 items per shop and 20 different items per order). The category decides which tools a vendor sees; the Master sets that per category. Licences for food, alcohol and medicine are checked per country.
- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it; then Preparing, Ready, driver, On my way, done. Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. Code goes in the monorepo as apps/store.

### Release 1.1: Paid launch (right after the beta)
''')

p.replace_once('docs/MASTER_PLAN.md',
'''- **Driver app.** Today this document puts driver mode inside the vendor app. An earlier conversation said a separate driver app is also needed. Options: (1) driver mode inside the vendor app; (2) driver mode first, a standalone driver app later; (3) a separate driver app from the start. Recommendation: option 2. Drivers only appear from Release 1.5 (a vendor's own team) and Release 4 (platform drivers), so the beta doesn't need one, and a standalone app can later reuse the shared tracking, proof-of-delivery and login code. **Decided 2026-12-15 by the user: option 2.** Driver mode is built inside the vendor app first (team drivers, Release 1.5); a standalone driver app comes later only if needed. Platform drivers (Release 4) stay after launch.
- **Folder and repository layout.** Today everything lives in one monorepo, `~/Desktop/lelelolo`. The folders `lelelolo-customer`, `lelelolo-vendor` and `lelelolo-driver` exist on the Desktop but are unused. Options: keep one monorepo, or split into one repository per app. Recommendation: keep one monorepo, so the order rules, privacy rules, design tokens and security tests exist once and the two apps cannot disagree.
- **Names for the base settings (approved 2026-12-16: the user answered go; Normal price and Discount price are to be confirmed when the price form is built).** The Master page that holds a Country's basics (proposed "Country settings"; today it is "Countries") and the field labels Time zone, Currency, Phone code, Date format and Distance unit (Language and Country are already in the Names table). Approved 2026-12-16 (the user answered go) for the Vendor's price fields: **Normal price**, **Discount price** and **Discount ends on** (Vendor, Catalog; the Customer sees the Discount price with the Normal price struck through, and the website shop page shows the same). A discount is live through the end of its last day in the territory's time zone; an order is charged the live price and keeps the Normal price on the order line (migration 0073).
''',
'''- **Driver app.** Today this document puts driver mode inside the vendor app. An earlier conversation said a separate driver app is also needed. Options: (1) driver mode inside the vendor app; (2) driver mode first, a standalone driver app later; (3) a separate driver app from the start. Recommendation: option 2. Drivers only appear from Release 1.5 (a vendor's own team) and Release 4 (platform drivers), so the beta doesn't need one, and a standalone app can later reuse the shared tracking, proof-of-delivery and login code. **Decided 2026-12-15 by the user: option 2.** Driver mode is built inside the vendor app first (team drivers, Release 1.5); a standalone driver app comes later only if needed. Platform drivers (Release 4) stay after launch.
- **Before or after the Bangkok launch?** Which of the 2026-12-30 additions (restaurant tools, Kitchen / BackStore, Franchise control, supermarket tools) must be ready for the first launch is not decided. Services and Products is.
- **Folder and repository layout.** Today everything lives in one monorepo, `~/Desktop/lelelolo`. The folders `lelelolo-customer`, `lelelolo-vendor`, `lelelolo-driver` and `lelelolo-store` exist on the Desktop but are unused. Options: keep one monorepo, or split into one repository per app. Recommendation: keep one monorepo, so the order rules, privacy rules, design tokens and security tests exist once and the two apps cannot disagree.
- **Names for the base settings (approved 2026-12-16: the user answered go; Normal price and Discount price are to be confirmed when the price form is built).** The Master page that holds a Country's basics (proposed "Country settings"; today it is "Countries") and the field labels Time zone, Currency, Phone code, Date format and Distance unit (Language and Country are already in the Names table). Approved 2026-12-16 (the user answered go) for the Vendor's price fields: **Normal price**, **Discount price** and **Discount ends on** (Vendor, Catalog; the Customer sees the Discount price with the Normal price struck through, and the website shop page shows the same). A discount is live through the end of its last day in the territory's time zone; an order is charged the live price and keeps the Normal price on the order line (migration 0073).
''')

p.replace_once('docs/STATUS.md',
'''
Last updated: 2026-12-29
Current version: 0.0.13
''',
'''
Last updated: 2026-12-30
Current version: 0.0.13
''')

p.replace_once('docs/STATUS.md',
'''## Current position
- Text like Grab (2026-12-18, patch 274): the text scale is now 12 / 15 / 17 / 20 / 26, measured from 36 Grab screenshots (docs/GRAB_STYLE_AUDIT.md). Seen only in tests: reload the Simulator and check. Controls (chips, pills, tab icon) were measured too and left alone: Grab's pills are not one size. Not verified: any screen on a phone.
''',
'''## Current position
- Services and Products (2026-12-30, patch 299, migration 0110 WRITTEN, NOT yet applied to TEST): the vendor app has two screens, Services and Products (they replace the catalog screen), with Edit service, Edit product and Move to Products; a product has Stock and no duration. Each item is saved on its own (save_offer, remove_offer) and the server's list wins, so a phone with an old copy no longer undoes changes made elsewhere. The customer order screen and the website shop page show two parts; an order with only products has no time slot and is picked up or delivered. Bugs fixed on the way: items never got the type product, so the Products filter found none; a removed item came back as hidden on a new phone (removed_at); saving an item could undo stock sold meanwhile. ORDER MATTERS: apply 0110 before running the new apps (they read offers.removed_at). Items a vendor removed before 0110 show once as Hidden. Not seen on a phone or in a browser. Still open: the shop's own details (name, hours) are still saved from the phone's copy, to be fixed before franchise editing.
- Plan change (2026-12-30, docs only): vendors can be restaurants and supermarkets; control levels Master, Franchise, Vendor with Vendor rules; a fourth app Kitchen / BackStore (one app, two names). See "Vendors of every kind" in MASTER_PLAN section 7 for the build order. Not built. Gaps found the same day: the customer shop page shows no description, address or opening hours and asks for sign-in before showing services (the plan says customers browse without logging in); the web shop address is /shop/<id>, the plan says /s/<shop-name>; Share in the customer app sends a lelelolo:// link.
- Next step: apply migration 0110 to TEST, try checklist item 95 on a phone, then Options, Delivery fee and Minimum order.
- Text like Grab (2026-12-18, patch 274): the text scale is now 12 / 15 / 17 / 20 / 26, measured from 36 Grab screenshots (docs/GRAB_STYLE_AUDIT.md). Seen only in tests: reload the Simulator and check. Controls (chips, pills, tab icon) were measured too and left alone: Grab's pills are not one size. Not verified: any screen on a phone.
''')

p.replace_once('docs/STATUS.md',
'''- **Vendors:** shop logo, banner and verification documents with the Verified badge DONE in Phase 21. Earnings screen, customer list with rebook reminders, shop visits, best sellers, Pro dates, search boost and shop colours DONE in Phase 22. Founding vendor badge DONE in Phase 24. Billing for Pro DONE in Phase 25A (test mode, switched off). Left: Pro quotes and invoices (Release 1.5).
- **Offers:** the "from" price on the card was already shown. Still no offer photos or variants.
- **Look Around:** DONE in Phase 21: filters for type, highest starting price and minimum rating, pins and cards use the profile photo (a letter when there is no photo). Left: the search is still done on the phone, not on the server.
''',
'''- **Vendors:** shop logo, banner and verification documents with the Verified badge DONE in Phase 21. Earnings screen, customer list with rebook reminders, shop visits, best sellers, Pro dates, search boost and shop colours DONE in Phase 22. Founding vendor badge DONE in Phase 24. Billing for Pro DONE in Phase 25A (test mode, switched off). Left: Pro quotes and invoices (Release 1.5).
- **Offers:** the "from" price on the card was already shown. Offer photos DONE (migration 0059). Services and Products separated with Stock on 2026-12-30 (migration 0110). Left: variants (Options).
- **Look Around:** DONE in Phase 21: filters for type, highest starting price and minimum rating, pins and cards use the profile photo (a letter when there is no photo). Left: the search is still done on the phone, not on the server.
''')

p.replace_once('docs/TEST_CHECKLIST.md',
'''95. [ ] Home like Grab: Home (Thai dummy data): the services that have a live discount (for example Plumbing and Cleaning) show a small badge like -20% on the icon; services without one show none. Website, Promos: make a Hero promo with a picture and a Promo promo: on Home the picture comes first with the title and a round chevron under it and the text line, then the other promos as a sideways row of cards. Remove the Hero: the usual one-card carousel comes back. A Hero without a picture looks like a normal card.
94. [ ] Offer cards: on Home (Thai dummy data) a row Offer cards sits under the promos with 2 cards, each with a picture area, the Discount price, the struck Normal price and the percent; tap one: its order screen opens (signed out: Sign in). Look Around: Vendors with a live discount show "Offer · 20% off". Website, Admin, Country settings: switch Show Offer cards on Home off for Thailand, save: the row disappears on Home after a refresh; set the limit to 1: one card; a limit of 0 or 31 cannot be saved. Vietnam and Japan Customers see only their own Country's cards.
''',
'''95. [ ] Home like Grab: Home (Thai dummy data): the services that have a live discount (for example Plumbing and Cleaning) show a small badge like -20% on the icon; services without one show none. Website, Promos: make a Hero promo with a picture and a Promo promo: on Home the picture comes first with the title and a round chevron under it and the text line, then the other promos as a sideways row of cards. Remove the Hero: the usual one-card carousel comes back. A Hero without a picture looks like a normal card.
95. [ ] Services and Products (migration 0110 on TEST first): Vendor app, Account shows Services and Products. Add a service (60 minutes) and a product (Stock 5, I deliver); each appears only in its own list. Edit product: change the price only and Save; the stock stays. Move to Products on a service: it moves and loses its minutes. Remove an item, sign out and in: it does not come back. Customer app, the shop: two parts, the product shows no minutes; add only the product: no time slot, only pick up or deliver; add both: the time is the service's time only. After ordering 2, the vendor's Stock says 3 within 30 seconds. Look Around, Filters, Products: the shop shows. Website shop page: the same two parts.
94. [ ] Offer cards: on Home (Thai dummy data) a row Offer cards sits under the promos with 2 cards, each with a picture area, the Discount price, the struck Normal price and the percent; tap one: its order screen opens (signed out: Sign in). Look Around: Vendors with a live discount show "Offer · 20% off". Website, Admin, Country settings: switch Show Offer cards on Home off for Thailand, save: the row disappears on Home after a refresh; set the limit to 1: one card; a limit of 0 or 31 cannot be saved. Vietnam and Japan Customers see only their own Country's cards.
''')

p.replace_once('packages/db-tests/src/cors.test.ts',
'''import { describe, expect, it } from 'vitest';
import { CORS, preflight } from '../../../supabase/functions/_shared/cors.ts';

''',
'''import { describe, expect, it } from 'vitest';
import { CORS, preflight } from '../../../supabase/functions/_shared/cors';

''')

p.replace_once('packages/db-tests/src/harness.ts',
'''  await db.exec(migration('0109_vendor_wording_messages.sql'));
  await db.exec(`
''',
'''  await db.exec(migration('0109_vendor_wording_messages.sql'));
  await db.exec(migration('0110_services_and_products.sql'));
  await db.exec(`
''')

p.replace_once('packages/i18n/src/messages/en.ts',
'''  'err.chooseCategory': 'Choose a category first',
  'err.serviceTitle': 'Every service needs a title',
  'err.paymentMethod': 'Choose at least one payment method for every service',
''',
'''  'err.chooseCategory': 'Choose a category first',
  'err.serviceTitle': 'Every item needs a title',
  'err.paymentMethod': 'Choose at least one payment method for every service',
''')

p.replace_once('packages/i18n/src/messages/en.ts',
'''  'validation.payMethod': 'Choose at least one payment method',
  'validation.chooseOne': 'Choose at least one service',
  'validation.checkOrder': 'Check your order and try again',
''',
'''  'validation.payMethod': 'Choose at least one payment method',
  'validation.chooseOne': 'Choose at least one item',
  'validation.checkOrder': 'Check your order and try again',
''')

p.replace_once('packages/i18n/src/messages/en.ts',
'''  'c.place.signInToOrder': 'Sign in to place an order.',
  'c.place.noServices': 'This vendor has not listed any services yet.',
  'c.place.chooseServices': 'Choose services',
  'c.place.priceDuration': '{{price}} · {{minutes}} min',
''',
'''  'c.place.signInToOrder': 'Sign in to place an order.',
  'c.place.noServices': 'This vendor has not listed anything yet.',
  'c.place.priceDuration': '{{price}} · {{minutes}} min',
''')

p.replace_once('packages/i18n/src/messages/en.ts',
'''  'vc.remove': 'Remove',
  'vc.addTitle': 'Add a service or product',
  'vc.title': 'Title',
''',
'''  'vc.remove': 'Remove',
  'vc.addService': 'Add a service',
  'vc.addProduct': 'Add a product',
  'vc.editService': 'Edit service',
  'vc.editProduct': 'Edit product',
  'vc.moveToProducts': 'Move to Products',
  'vc.moveToProducts.help': 'It will show under Products, with stock and without a duration. You can not move it back yet.',
  'vc.noServices': 'No services yet. Add your first one below.',
  'vc.noProducts': 'No products yet. Add your first one below.',
  'vc.howGet': 'How customers get it',
  'vc.removeAsk': 'It leaves your shop. Past orders keep it.',
  'vc.title': 'Title',
''')

p.replace_once('packages/i18n/src/messages/en.ts',
'''  'vc.photo.remove': 'Remove photo',
  'vc.photo.saveFirst': 'Save your shop first, then you can add a photo to this service',
  'vs.intro': 'Customers see you as "available now" only when you are online and inside these hours.',
''',
'''  'vc.photo.remove': 'Remove photo',
  'vc.photo.saveFirst': 'Save your shop first, then you can add a photo',
  'vs.intro': 'Customers see you as "available now" only when you are online and inside these hours.',
''')

p.replace_once('packages/i18n/src/messages/en.ts',
'''  'vh.shopProfile': 'Shop profile',
  'vh.services': 'Services and products',
  'vh.hours': 'Weekly hours',
''',
'''  'vh.shopProfile': 'Shop profile',
  'vh.services': 'Services',
  'vh.products': 'Products',
  'vh.hours': 'Weekly hours',
''')

p.replace_once('packages/i18n/src/messages/en.ts',
'''  'err.noStock': 'Not enough in stock',
  'err.notToday': 'This item is not available today',
''',
'''  'err.noStock': 'Not enough in stock',
  'err.productsNoTime': 'Products do not need a time slot. Turn off the time and try again',
  'err.notToday': 'This item is not available today',
''')

p.replace_once('packages/i18n/src/messages/th.ts',
'''  'err.chooseCategory': 'เลือกหมวดหมู่ก่อน',
  'err.serviceTitle': 'ทุกบริการต้องมีชื่อ',
  'err.paymentMethod': 'เลือกวิธีชำระเงินอย่างน้อยหนึ่งวิธีสำหรับทุกบริการ',
''',
'''  'err.chooseCategory': 'เลือกหมวดหมู่ก่อน',
  'err.serviceTitle': 'ทุกรายการต้องมีชื่อ',
  'err.paymentMethod': 'เลือกวิธีชำระเงินอย่างน้อยหนึ่งวิธีสำหรับทุกบริการ',
''')

p.replace_once('packages/i18n/src/messages/th.ts',
'''  'validation.payMethod': 'เลือกวิธีชำระเงินอย่างน้อยหนึ่งวิธี',
  'validation.chooseOne': 'เลือกบริการอย่างน้อยหนึ่งรายการ',
  'validation.checkOrder': 'ตรวจสอบคำสั่งซื้อของคุณแล้วลองอีกครั้ง',
''',
'''  'validation.payMethod': 'เลือกวิธีชำระเงินอย่างน้อยหนึ่งวิธี',
  'validation.chooseOne': 'เลือกอย่างน้อยหนึ่งรายการ',
  'validation.checkOrder': 'ตรวจสอบคำสั่งซื้อของคุณแล้วลองอีกครั้ง',
''')

p.replace_once('packages/i18n/src/messages/th.ts',
'''  'c.place.signInToOrder': 'เข้าสู่ระบบเพื่อสั่งบริการ',
  'c.place.noServices': 'ผู้ให้บริการรายนี้ยังไม่ได้ลงรายการบริการ',
  'c.place.chooseServices': 'เลือกบริการ',
  'c.place.priceDuration': '{{price}} · {{minutes}} นาที',
''',
'''  'c.place.signInToOrder': 'เข้าสู่ระบบเพื่อสั่งบริการ',
  'c.place.noServices': 'ผู้ให้บริการรายนี้ยังไม่ได้ลงรายการใด ๆ',
  'c.place.priceDuration': '{{price}} · {{minutes}} นาที',
''')

p.replace_once('packages/i18n/src/messages/th.ts',
'''  'vc.remove': 'ลบ',
  'vc.addTitle': 'เพิ่มบริการหรือสินค้า',
  'vc.title': 'ชื่อ',
''',
'''  'vc.remove': 'ลบ',
  'vc.addService': 'เพิ่มบริการ',
  'vc.addProduct': 'เพิ่มสินค้า',
  'vc.editService': 'แก้ไขบริการ',
  'vc.editProduct': 'แก้ไขสินค้า',
  'vc.moveToProducts': 'ย้ายไปที่สินค้า',
  'vc.moveToProducts.help': 'รายการนี้จะแสดงในสินค้า มีจำนวนสินค้าและไม่มีเวลาที่ใช้ ตอนนี้ยังย้ายกลับไม่ได้',
  'vc.noServices': 'ยังไม่มีบริการ เพิ่มรายการแรกด้านล่าง',
  'vc.noProducts': 'ยังไม่มีสินค้า เพิ่มรายการแรกด้านล่าง',
  'vc.howGet': 'ลูกค้ารับสินค้าอย่างไร',
  'vc.removeAsk': 'รายการนี้จะออกจากร้าน คำสั่งซื้อเดิมยังคงอยู่',
  'vc.title': 'ชื่อ',
''')

p.replace_once('packages/i18n/src/messages/th.ts',
'''  'vc.photo.remove': 'ลบรูป',
  'vc.photo.saveFirst': 'บันทึกร้านก่อน แล้วจึงเพิ่มรูปให้บริการนี้ได้',
  'vs.intro': 'ลูกค้าจะเห็นว่าคุณ "พร้อมให้บริการตอนนี้" ก็ต่อเมื่อคุณออนไลน์และอยู่ในช่วงเวลาเหล่านี้',
''',
'''  'vc.photo.remove': 'ลบรูป',
  'vc.photo.saveFirst': 'บันทึกร้านก่อน แล้วจึงเพิ่มรูปได้',
  'vs.intro': 'ลูกค้าจะเห็นว่าคุณ "พร้อมให้บริการตอนนี้" ก็ต่อเมื่อคุณออนไลน์และอยู่ในช่วงเวลาเหล่านี้',
''')

p.replace_once('packages/i18n/src/messages/th.ts',
'''  'vh.shopProfile': 'โปรไฟล์ร้าน',
  'vh.services': 'บริการและสินค้า',
  'vh.hours': 'เวลาทำการรายสัปดาห์',
''',
'''  'vh.shopProfile': 'โปรไฟล์ร้าน',
  'vh.services': 'บริการ',
  'vh.products': 'สินค้า',
  'vh.hours': 'เวลาทำการรายสัปดาห์',
''')

p.replace_once('packages/i18n/src/messages/th.ts',
'''  'err.noStock': 'มีสินค้าไม่พอ',
  'err.notToday': 'สินค้านี้ไม่มีให้บริการวันนี้',
''',
'''  'err.noStock': 'มีสินค้าไม่พอ',
  'err.productsNoTime': 'สินค้าไม่ต้องจองเวลา ปิดการจองเวลาแล้วลองอีกครั้ง',
  'err.notToday': 'สินค้านี้ไม่มีให้บริการวันนี้',
''')

p.replace_once('packages/supabase/src/shop.test.ts',
'''import { OfferDraftSchema, type ShopDraft } from '@lelelolo/vendor-core';
import { createShopApi, shopPayload } from './shop';

''',
'''import { OfferDraftSchema, type ShopDraft } from '@lelelolo/vendor-core';
import { createShopApi, offerPayload, shopPayload } from './shop';

''')

p.replace_once('packages/supabase/src/shop.test.ts',
'''describe('shop payload', () => {
  it('trims the name, sends the location and offers, and never anything about approval or the photo file', () => {
    const p = shopPayload(shop);
    expect(p).toMatchObject({ shopName: 'Somchai', categoryId: CAT, lat: 13.75, lng: 100.5 });
    expect(p.offers[0]).toMatchObject({ id: null, title: 'Fix tap', priceMinor: 35000, paymentMethods: ['cash'] });
    expect(JSON.stringify(p)).not.toMatch(/approv|online|file:/i);
  });
  it('sends null for a missing location and keeps an existing offer id', () => {
    const p = shopPayload({ ...shop, location: null, offers: [{ ...offer, id: uid(1) }] });
    expect(p.lat).toBeNull();
    expect(p.offers[0]?.id).toBe(uid(1));
  });
''',
'''describe('shop payload', () => {
  it('trims the name, sends the location but not the items, and never anything about approval or the photo file', () => {
    const p = shopPayload(shop);
    expect(p).toMatchObject({ shopName: 'Somchai', categoryId: CAT, lat: 13.75, lng: 100.5 });
    expect(p).not.toHaveProperty('offers');
    expect(JSON.stringify(p)).not.toMatch(/approv|online|file:/i);
  });
  it('sends null for a missing location', () => {
    expect(shopPayload({ ...shop, location: null }).lat).toBeNull();
  });
  it('an item keeps its id and type; a product never sends a duration', () => {
    expect(offerPayload(offer)).toMatchObject({ id: null, type: 'service', title: 'Fix tap', priceMinor: 35000, paymentMethods: ['cash'], stock: null });
    expect(offerPayload({ ...offer, id: uid(1), type: 'product', durationMinutes: 60 })).toMatchObject({ id: uid(1), type: 'product', durationMinutes: null });
  });
  it('sends the stock only for a new item or when it was changed, so sales are not undone', () => {
    const saved = { ...offer, id: uid(1), type: 'product' as const, stock: 5 };
    expect(offerPayload({ ...saved, title: 'New name' }, saved)).not.toHaveProperty('stock');
    expect(offerPayload({ ...saved, stock: 8 }, saved)).toHaveProperty('stock', 8);
    expect(offerPayload({ ...saved, stock: null }, saved)).toHaveProperty('stock', null);
    expect(offerPayload({ ...offer, type: 'product', stock: 5 })).toHaveProperty('stock', 5);
  });
''')

p.replace_once('packages/supabase/src/shop.test.ts',
'''describe('shop api', () => {
  it('saves through the server function and returns offer ids in order', async () => {
    const { client, spy } = fake([{ data: { offerIds: [uid(1)] } }]);
    const r = await createShopApi(client).saveShop(shop);
    expect(r).toEqual({ ok: true, data: [uid(1)] });
    expect(spy).toHaveBeenCalledWith('rpc', 'save_vendor_shop', { p_shop: expect.objectContaining({ shopName: 'Somchai' }) });
  });
''',
'''describe('shop api', () => {
  it('saves the shop details through the server function', async () => {
    const { client, spy } = fake([{ data: { offerIds: [] } }]);
    expect(await createShopApi(client).saveShop(shop)).toEqual({ ok: true, data: null });
    expect(spy).toHaveBeenCalledWith('rpc', 'save_vendor_shop', { p_shop: expect.objectContaining({ shopName: 'Somchai' }) });
  });
  it('saves and removes one item; a strange answer is an error', async () => {
    const { client, spy } = fake([{ data: uid(1) }]);
    expect(await createShopApi(client).saveOffer(offer)).toEqual({ ok: true, data: uid(1) });
    expect(spy).toHaveBeenCalledWith('rpc', 'save_offer', { p_offer: expect.objectContaining({ type: 'service', title: 'Fix tap' }) });
    expect((await createShopApi(fake([{ data: null }]).client).saveOffer(offer)).ok).toBe(false);
    expect(await createShopApi(client).removeOffer(uid(1))).toEqual({ ok: true, data: null });
    expect(spy).toHaveBeenCalledWith('rpc', 'remove_offer', { p_offer: uid(1) });
  });
  it('loads items with type and stock, leaving out removed ones', async () => {
    const { client, spy } = fake([{ data: [{ id: uid(2), type: 'product', title: 'Soap', price_minor: 900, price_is_from: false, duration_minutes: null, service_location: 'vendor_delivers', payment_methods: ['cash'], active: true, stock: 7 }] }]);
    const r = await createShopApi(client).loadOffers(uid(1));
    expect(r.ok && r.data[0]).toMatchObject({ id: uid(2), type: 'product', stock: 7 });
    expect(spy).toHaveBeenCalledWith('is', 'removed_at', null);
  });
''')

p.replace_once('packages/supabase/src/shop.ts',
'''import { z } from 'zod';
import { isUuid, nameFrom, PaymentMethodSchema, ServiceLocationSchema, type CategoryInfo } from '@lelelolo/types';
import { createContentTextsApi } from './contentTexts';
''',
'''import { z } from 'zod';
import { isUuid, nameFrom, PaymentMethodSchema, ServiceLocationSchema, toItemType, type CategoryInfo } from '@lelelolo/types';
import { createContentTextsApi } from './contentTexts';
''')

p.replace_once('packages/supabase/src/shop.ts',
'''const OfferRow = z.object({
  id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), discount_price_minor: z.number().int().nullable().optional(), discount_ends_on: z.string().nullable().optional(), price_is_from: z.boolean(), duration_minutes: z.number().int().nullable(),
  service_location: ServiceLocationSchema, payment_methods: z.array(PaymentMethodSchema), active: z.boolean(), photo_path: z.string().nullable().optional(),
''',
'''const OfferRow = z.object({
  id: z.string().uuid(), type: z.string().optional(), stock: z.number().int().nullable().optional(), title: z.string(), price_minor: z.number().int(), discount_price_minor: z.number().int().nullable().optional(), discount_ends_on: z.string().nullable().optional(), price_is_from: z.boolean(), duration_minutes: z.number().int().nullable(),
  service_location: ServiceLocationSchema, payment_methods: z.array(PaymentMethodSchema), active: z.boolean(), photo_path: z.string().nullable().optional(),
''')

p.replace_once('packages/supabase/src/shop.ts',
'''const CategoryRow = z.object({ id: z.string().uuid(), name: z.string(), instant_request: z.boolean() });
const SaveResult = z.object({ offerIds: z.array(z.string().uuid()) });

/** The exact JSON the save_vendor_shop function expects (see 0005). Nothing else about the shop is sent. */
export const shopPayload = (shop: ShopDraft) => ({
''',
'''const CategoryRow = z.object({ id: z.string().uuid(), name: z.string(), instant_request: z.boolean() });
const OFFER_COLUMNS = 'id, type, title, price_minor, discount_price_minor, discount_ends_on, price_is_from, duration_minutes, service_location, payment_methods, active, stock, photo_path';
const toOfferDraft = (x: z.infer<typeof OfferRow>): OfferDraft => ({
  id: x.id, type: toItemType(x.type), title: x.title, priceMinor: x.price_minor, discountPriceMinor: x.discount_price_minor ?? null, discountEndsOn: x.discount_ends_on ?? null, priceIsFrom: x.price_is_from, durationMinutes: x.duration_minutes ?? undefined,
  serviceLocation: x.service_location, paymentMethods: x.payment_methods, active: x.active, stock: x.stock ?? null, photoPath: x.photo_path ?? null,
});

/** The shop's own details, as save_vendor_shop expects them (0110). Services and products are saved one by one with save_offer. */
export const shopPayload = (shop: ShopDraft) => ({
''')

p.replace_once('packages/supabase/src/shop.ts',
'''  schedule: shop.schedule.map((s) => ({ weekday: s.weekday, start: s.start, end: s.end })),
  offers: shop.offers.map((o) => ({
    id: o.id ?? null, title: o.title, priceMinor: o.priceMinor, discountPriceMinor: o.discountPriceMinor ?? null, discountEndsOn: o.discountEndsOn ?? null, priceIsFrom: o.priceIsFrom, durationMinutes: o.durationMinutes ?? null,
    serviceLocation: o.serviceLocation, paymentMethods: o.paymentMethods, active: o.active,
  })),
});
''',
'''  schedule: shop.schedule.map((s) => ({ weekday: s.weekday, start: s.start, end: s.end })),
});

/** One service or product for save_offer. The stock is sent only for a new item or when the vendor typed another number, so a sale made meanwhile is never undone. */
export const offerPayload = (o: OfferDraft, before?: OfferDraft) => ({
  id: o.id ?? null, type: o.type, title: o.title, priceMinor: o.priceMinor, discountPriceMinor: o.discountPriceMinor ?? null, discountEndsOn: o.discountEndsOn ?? null, priceIsFrom: o.priceIsFrom,
  durationMinutes: o.type === 'product' ? null : o.durationMinutes ?? null, serviceLocation: o.serviceLocation, paymentMethods: o.paymentMethods, active: o.active,
  ...(o.id === undefined || (o.stock ?? null) !== (before?.stock ?? null) ? { stock: o.stock ?? null } : {}),
});
''')

p.replace_once('packages/supabase/src/shop.ts',
'''      client.from('vendors').select('shop_name, category_id, lat, lng, schedule, approval_status, online, profile_photo_path').eq('id', userId).maybeSingle(),
      client.from('offers').select('id, title, price_minor, discount_price_minor, discount_ends_on, price_is_from, duration_minutes, service_location, payment_methods, active, photo_path').eq('vendor_id', userId).order('title'),
    ]);
''',
'''      client.from('vendors').select('shop_name, category_id, lat, lng, schedule, approval_status, online, profile_photo_path').eq('id', userId).maybeSingle(),
      client.from('offers').select(OFFER_COLUMNS).eq('vendor_id', userId).is('removed_at', null).order('title'),
    ]);
''')

p.replace_once('packages/supabase/src/shop.ts',
'''      schedule: r.schedule, approval: r.approval_status, online: r.online,
      offers: offers.data.map<OfferDraft>((x) => ({
        id: x.id, title: x.title, priceMinor: x.price_minor, discountPriceMinor: x.discount_price_minor ?? null, discountEndsOn: x.discount_ends_on ?? null, priceIsFrom: x.price_is_from, durationMinutes: x.duration_minutes ?? undefined,
        serviceLocation: x.service_location, paymentMethods: x.payment_methods, active: x.active, photoPath: x.photo_path ?? null,
      })),
    });
''',
'''      schedule: r.schedule, approval: r.approval_status, online: r.online,
      offers: offers.data.map(toOfferDraft),
    });
''')

p.replace_once('packages/supabase/src/shop.ts',
'''
  /** Saves the whole shop. Resolves to the server ids of the offers, in the order sent. */
  async saveShop(shop: ShopDraft): Promise<ApiResult<string[]>> {
    if (shop.categoryId !== null && !isUuid(shop.categoryId)) return { ok: false, message: translate('shop.pickCategory') };
    const { data, error } = await client.rpc('save_vendor_shop', { p_shop: shopPayload(shop) });
    if (error) return failed(error);
    const res = SaveResult.safeParse(data);
    return res.success ? ok(res.data.offerIds) : unexpected();
  },
''',
'''
  /** The vendor's services and products as the server holds them now, hidden ones included, removed ones not. */
  async loadOffers(userId: string): Promise<ApiResult<OfferDraft[]>> {
    const { data, error } = await client.from('offers').select(OFFER_COLUMNS).eq('vendor_id', userId).is('removed_at', null).order('title');
    if (error) return failed(error);
    const rows = z.array(OfferRow).safeParse(data);
    return rows.success ? ok(rows.data.map(toOfferDraft)) : unexpected();
  },

  /** Saves the shop's own details (name, category, place, hours). */
  async saveShop(shop: ShopDraft): Promise<ApiResult<null>> {
    if (shop.categoryId !== null && !isUuid(shop.categoryId)) return { ok: false, message: translate('shop.pickCategory') };
    const { error } = await client.rpc('save_vendor_shop', { p_shop: shopPayload(shop) });
    return error ? failed(error) : ok(null);
  },

  /** Saves one service or product. Resolves to its id. */
  async saveOffer(offer: OfferDraft, before?: OfferDraft): Promise<ApiResult<string>> {
    const { data, error } = await client.rpc('save_offer', { p_offer: offerPayload(offer, before) });
    if (error) return failed(error);
    return isUuid(data) ? ok(data) : unexpected();
  },

  async removeOffer(id: string): Promise<ApiResult<null>> {
    const { error } = await client.rpc('remove_offer', { p_offer: id });
    return error ? failed(error) : ok(null);
  },
''')

p.replace_once('packages/supabase/src/shopfront.test.ts',
'''  });
  it('favourites and the public page', async () => {
''',
'''  });
  it('changes the section and the switch without sending the stock', async () => {
    const { client, spy } = fake({});
    await createShopFrontApi(client).setOfferSection(ID, null, false);
    expect(spy).toHaveBeenCalledWith('rpc', 'set_offer_section', { p_offer: ID, p_section: null, p_available: false });
  });
  it('favourites and the public page', async () => {
''')

p.replace_once('packages/supabase/src/shopfront.ts',
'''
const OFFER_COLUMNS = 'id, title, price_minor, discount_price_minor, discount_ends_on, duration_minutes, section_id, stock, available, photo_path';

''',
'''
const OFFER_COLUMNS = 'id, type, title, price_minor, discount_price_minor, discount_ends_on, duration_minutes, section_id, stock, available, photo_path';

''')

p.replace_once('packages/supabase/src/shopfront.ts',
'''    },
    setOfferFront: (offerId: string, sectionId: string | null, stock: number | null, available: boolean): Promise<ApiResult<null>> =>
      call('set_offer_front', { p_offer: offerId, p_section: sectionId, p_stock: stock, p_available: available }),

''',
'''    },
    /** The section and the Available today switch. The stock is changed with the item itself (saveOffer). */
    setOfferSection: (offerId: string, sectionId: string | null, available: boolean): Promise<ApiResult<null>> =>
      call('set_offer_section', { p_offer: offerId, p_section: sectionId, p_available: available }),

''')

p.replace_once('packages/types/src/booking.test.ts',
'''    expect(bookingDurationMinutes([{ durationMinutes: 90, quantity: 1 }, { quantity: 2 }])).toBe(210);
  });
''',
'''    expect(bookingDurationMinutes([{ durationMinutes: 90, quantity: 1 }, { quantity: 2 }])).toBe(210);
    // Products take none of the vendor's time.
    expect(bookingDurationMinutes([{ type: 'service', durationMinutes: 45, quantity: 1 }, { type: 'product', quantity: 3 }])).toBe(45);
    expect(bookingDurationMinutes([{ type: 'product', quantity: 3 }])).toBe(0);
  });
''')

p.replace_once('packages/types/src/booking.ts',
'''import { translate, type TranslationKey } from '@lelelolo/i18n';
import { paymentMethods } from './domain';
import { slotsOverlap, toMinutes, type ScheduleSlot } from './availability';

/** Matches the database: an offer without a duration books 60 minutes (place_order in 0003). */
export const DEFAULT_DURATION_MINUTES = 60;
''',
'''import { translate, type TranslationKey } from '@lelelolo/i18n';
import { paymentMethods, type ItemType } from './domain';
import { slotsOverlap, toMinutes, type ScheduleSlot } from './availability';

/** Matches the database: a service without a duration books 60 minutes, a product books none (place_order in 0110). */
export const DEFAULT_DURATION_MINUTES = 60;
''')

p.replace_once('packages/types/src/booking.ts',
'''
export type BookableItem = { durationMinutes?: number | undefined; quantity: number };

/** Total booking length: each service's duration times its quantity. */
export const bookingDurationMinutes = (items: readonly BookableItem[]): number =>
  items.reduce((sum, i) => sum + (i.durationMinutes ?? DEFAULT_DURATION_MINUTES) * i.quantity, 0);

''',
'''
export type BookableItem = { type?: ItemType; durationMinutes?: number | undefined; quantity: number };

/** Total booking length: each service's duration times its quantity. Products take none of the vendor's time. */
export const bookingDurationMinutes = (items: readonly BookableItem[]): number =>
  items.reduce((sum, i) => sum + (i.type === 'product' ? 0 : i.durationMinutes ?? DEFAULT_DURATION_MINUTES) * i.quantity, 0);

''')

p.replace_once('packages/types/src/domain.ts',
'''export const OfferTypeSchema = z.enum(offerTypes);

''',
'''export const OfferTypeSchema = z.enum(offerTypes);

/** What a vendor sells today: Services and Products (the other offer types come in later releases). */
export const itemTypes = ['service', 'product'] as const;
export const ItemTypeSchema = z.enum(itemTypes);
export type ItemType = z.infer<typeof ItemTypeSchema>;
/** Anything that is not a product counts as a service, including rows and phone drafts saved before the type existed. */
export const toItemType = (type: string | null | undefined): ItemType => (type === 'product' ? 'product' : 'service');

''')

p.replace_once('packages/types/src/orderView.ts',
'''    [/not enough stock/i, 'err.noStock'],
    [/not available today/i, 'err.notToday'],
''',
'''    [/not enough stock/i, 'err.noStock'],
    [/only products has no time slot/i, 'err.productsNoTime'],
    [/unknown offer/i, 'err.targetGone'],
    [/too many offers/i, 'err.tooMany'],
    [/not available today/i, 'err.notToday'],
''')

p.replace_once('packages/types/src/shopfront.test.ts',
'''  it('reads offers from an older database', () => {
    expect(toOfferFront({ id: ID, title: 'Tap', price_minor: 100 })).toMatchObject({ sectionId: null, stock: null, available: true, soldOut: false });
  });
''',
'''  it('reads offers from an older database', () => {
    expect(toOfferFront({ id: ID, type: 'product', title: 'Tap', price_minor: 100 }).type).toBe('product');
    expect(toOfferFront({ id: ID, title: 'Tap', price_minor: 100 })).toMatchObject({ type: 'service', sectionId: null, stock: null, available: true, soldOut: false });
  });
''')

p.replace_once('packages/types/src/shopfront.ts',
'''import { offerPrice } from './offerPrice';

''',
'''import { offerPrice } from './offerPrice';
import { toItemType, type ItemType } from './domain';

''')

p.replace_once('packages/types/src/shopfront.ts',
'''export const OfferFrontRowSchema = z.object({
  id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), duration_minutes: z.number().int().nullable().optional(),
  discount_price_minor: z.number().int().nullable().optional(), discount_ends_on: z.string().nullable().optional(),
''',
'''export const OfferFrontRowSchema = z.object({
  id: z.string().uuid(), type: z.string().optional(), title: z.string(), price_minor: z.number().int(), duration_minutes: z.number().int().nullable().optional(),
  discount_price_minor: z.number().int().nullable().optional(), discount_ends_on: z.string().nullable().optional(),
''')

p.replace_once('packages/types/src/shopfront.ts',
'''/** priceMinor is the Normal price; payMinor is what is charged today (the Discount price while it is live). */
export type OfferFront = { id: string; title: string; priceMinor: number; payMinor: number; discountPercent: number | null; durationMinutes: number | undefined; sectionId: string | null; stock: number | null; available: boolean; soldOut: boolean; photoPath: string | null };
/** Sold out when the shop switched it off for today, or a counted item has none left. */
''',
'''/** priceMinor is the Normal price; payMinor is what is charged today (the Discount price while it is live). */
export type OfferFront = { id: string; type: ItemType; title: string; priceMinor: number; payMinor: number; discountPercent: number | null; durationMinutes: number | undefined; sectionId: string | null; stock: number | null; available: boolean; soldOut: boolean; photoPath: string | null };
/** Sold out when the shop switched it off for today, or a counted item has none left. */
''')

p.replace_once('packages/types/src/shopfront.ts',
'''  const price = offerPrice(r.price_minor, r.discount_price_minor, r.discount_ends_on);
  return { id: r.id, title: r.title, priceMinor: r.price_minor, payMinor: price.payMinor, discountPercent: price.percent, durationMinutes: r.duration_minutes ?? undefined, sectionId: r.section_id ?? null, stock, available, soldOut: isSoldOut(available, stock), photoPath: r.photo_path ?? null };
};
''',
'''  const price = offerPrice(r.price_minor, r.discount_price_minor, r.discount_ends_on);
  return { id: r.id, type: toItemType(r.type), title: r.title, priceMinor: r.price_minor, payMinor: price.payMinor, discountPercent: price.percent, durationMinutes: r.duration_minutes ?? undefined, sectionId: r.section_id ?? null, stock, available, soldOut: isSoldOut(available, stock), photoPath: r.photo_path ?? null };
};
''')

p.replace_once('packages/types/src/shopfront.ts',
'''  sections: z.array(z.object({ id: z.string().uuid(), title: z.string() })),
  offers: z.array(z.object({ id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), discount_price_minor: z.number().int().nullable().optional(), discount_percent: z.number().int().nullable().optional(), section_id: z.string().uuid().nullable(), sold_out: z.boolean() })),
});
''',
'''  sections: z.array(z.object({ id: z.string().uuid(), title: z.string() })),
  offers: z.array(z.object({ id: z.string().uuid(), type: z.string().optional(), title: z.string(), price_minor: z.number().int(), discount_price_minor: z.number().int().nullable().optional(), discount_percent: z.number().int().nullable().optional(), section_id: z.string().uuid().nullable(), sold_out: z.boolean() })),
});
''')

p.replace_once('packages/vendor-core/src/shop.ts',
'''import { labelMap, translate } from '@lelelolo/i18n';
import { PaymentMethodSchema, ServiceLocationSchema, type ScheduleSlot } from '@lelelolo/types';

''',
'''import { labelMap, translate } from '@lelelolo/i18n';
import { ItemTypeSchema, PaymentMethodSchema, ServiceLocationSchema, type ItemType, type ScheduleSlot, type ServiceLocationValue } from '@lelelolo/types';

''')

p.replace_once('packages/vendor-core/src/shop.ts',
'''  id: z.string().uuid().optional(), // set once the offer exists on the server
  title: z.string().trim().min(1, 'validation.addTitle').max(120),
''',
'''  id: z.string().uuid().optional(), // set once the offer exists on the server
  type: ItemTypeSchema.default('service'),
  title: z.string().trim().min(1, 'validation.addTitle').max(120),
''')

p.replace_once('packages/vendor-core/src/shop.ts',
'''  active: z.boolean().default(true),
  /** Picture of the service (set with set_offer_photo, never sent by save_vendor_shop). */
  photoPath: z.string().nullable().optional(),
''',
'''  active: z.boolean().default(true),
  /** How many are left; null when the vendor does not count. Orders lower it on the server. */
  stock: z.number().int().nonnegative().nullable().optional(),
  /** Picture of the item (set with set_offer_photo, never sent with the item). */
  photoPath: z.string().nullable().optional(),
''')

p.replace_once('packages/vendor-core/src/shop.ts',
'''export type OfferDraft = z.infer<typeof OfferDraftSchema>;

''',
'''export type OfferDraft = z.infer<typeof OfferDraftSchema>;

/** Where a service can happen, and how a customer can get a product. The first one is the starting choice. */
export const locationsFor: Readonly<Record<ItemType, readonly ServiceLocationValue[]>> = {
  service: ['at_customer', 'at_vendor', 'either', 'online'],
  product: ['vendor_delivers', 'at_vendor', 'either'],
};

/** Move to Products: a product has no duration, and "I come to you" becomes "I deliver". */
export const moveToProducts = (o: OfferDraft): OfferDraft => ({
  ...o, type: 'product', durationMinutes: undefined,
  serviceLocation: locationsFor.product.includes(o.serviceLocation) ? o.serviceLocation : 'vendor_delivers',
});

/** The same item: by server id, or the very same draft while it has none. */
export const isSameOffer = (a: OfferDraft, b: OfferDraft): boolean => a === b || (a.id !== undefined && a.id === b.id);

''')

p.replace_once('packages/vendor-core/src/store.test.ts',
'''import { initialVendorState, isBlankShop, vendorReducer, type ServerShop, type VendorAction, type VendorState } from './store';
import { OfferDraftSchema } from './shop';
import { openDay } from './schedule';
''',
'''import { initialVendorState, isBlankShop, vendorReducer, type ServerShop, type VendorAction, type VendorState } from './store';
import { locationsFor, moveToProducts, OfferDraftSchema } from './shop';
import { openDay } from './schedule';
''')

p.replace_once('packages/vendor-core/src/store.test.ts',
'''    expect(on.online).toBe(true);
    const broken = run(approved, { type: 'toggle_offer', index: 0 }, { type: 'set_online', online: true, nowMs: T0 });
    expect(broken.online).toBe(false);
''',
'''    expect(on.online).toBe(true);
    const broken = run(approved, { type: 'change_offer', before: offer, offer: { ...offer, active: false } }, { type: 'set_online', online: true, nowMs: T0 });
    expect(broken.online).toBe(false);
''')

p.replace_once('packages/vendor-core/src/store.test.ts',
'''    let s = complete();
    s = run(s, { type: 'remove_offer', index: 0 });
    expect(s.offers).toHaveLength(0);
''',
'''    let s = complete();
    s = run(s, { type: 'remove_offer', offer });
    expect(s.offers).toHaveLength(0);
''')

p.replace_once('packages/vendor-core/src/store.test.ts',
'''  const id1 = '123e4567-e89b-12d3-a456-426614174001';
  it('stores the server ids on offers, in the order they were sent', () => {
    const two = run(complete(), { type: 'add_offer', offer: { ...offer, title: 'B' } });
    const s = run(two, { type: 'offers_saved', ids: [id1, '123e4567-e89b-12d3-a456-426614174002'] });
    expect(s.offers.map((o) => o.id)).toEqual([id1, '123e4567-e89b-12d3-a456-426614174002']);
  });
  it('ignores a late answer when the offer list changed meanwhile', () => {
    const s = complete();
    expect(run(s, { type: 'offers_saved', ids: [id1, 'extra'] })).toEqual(s);
  });
''',
'''  const id1 = '123e4567-e89b-12d3-a456-426614174001';
  const id2 = '123e4567-e89b-12d3-a456-426614174002';
  it('a draft gets its server id, and only that draft', () => {
    const b = { ...offer, title: 'B' };
    const s = run(complete(), { type: 'add_offer', offer: b }, { type: 'change_offer', before: b, offer: { ...b, id: id2 } });
    expect(s.offers.map((o) => [o.title, o.id])).toEqual([['Fix tap', undefined], ['B', id2]]);
  });
  it('takes saved items from the server (changed or removed elsewhere) and keeps drafts not sent yet', () => {
    const start = run(complete(), { type: 'offers_loaded', offers: [{ ...offer, id: id1, title: 'Old name' }, { ...offer, id: id2, title: 'Gone' }] });
    const s = run(start, { type: 'offers_loaded', offers: [{ ...offer, id: id1, title: 'New name' }] });
    expect(s.offers.map((o) => o.title)).toEqual(['New name', 'Fix tap']);
  });
  it('changes and removes a saved item by its id, even when the list was reloaded meanwhile', () => {
    const old = { ...offer, id: id1 };
    const s = run(complete(), { type: 'offers_loaded', offers: [{ ...offer, id: id1 }] }, { type: 'change_offer', before: old, offer: { ...old, title: 'Edited' } });
    expect(s.offers[0]?.title).toBe('Edited');
    expect(run(s, { type: 'remove_offer', offer: old }).offers.map((o) => o.id)).toEqual([undefined]);
  });
  it('Move to Products drops the duration and offers a way to get the product', () => {
    expect(moveToProducts({ ...offer, id: id1, durationMinutes: 60, stock: 4 })).toMatchObject({ id: id1, type: 'product', durationMinutes: undefined, serviceLocation: 'vendor_delivers', stock: 4 });
    expect(moveToProducts({ ...offer, serviceLocation: 'at_vendor' }).serviceLocation).toBe('at_vendor');
    expect(locationsFor.service).not.toContain('vendor_delivers');
  });
''')

p.replace_once('packages/vendor-core/src/store.ts',
'''import { translate } from '@lelelolo/i18n';
import { canGoOnline, publishBlockers, shouldGoOffline, type ApprovalState, type OfferDraft, type ShopDraft } from './shop';
import { normalizeSlots } from './schedule';
''',
'''import { translate } from '@lelelolo/i18n';
import { canGoOnline, isSameOffer, publishBlockers, shouldGoOffline, type ApprovalState, type OfferDraft, type ShopDraft } from './shop';
import { normalizeSlots } from './schedule';
''')

p.replace_once('packages/vendor-core/src/store.ts',
'''  | { type: 'photo_uploaded'; path: string }
  | { type: 'offers_saved'; ids: readonly string[] } // server ids, in the order sent
  | { type: 'server_status'; approval: ApprovalState; online: boolean } // the server's current answer
''',
'''  | { type: 'photo_uploaded'; path: string }
  | { type: 'offers_loaded'; offers: readonly OfferDraft[] } // what the server holds now
  | { type: 'server_status'; approval: ApprovalState; online: boolean } // the server's current answer
''')

p.replace_once('packages/vendor-core/src/store.ts',
'''  | { type: 'add_offer'; offer: OfferDraft }
  | { type: 'toggle_offer'; index: number }
  | { type: 'remove_offer'; index: number }
  | { type: 'set_schedule'; schedule: readonly ScheduleSlot[] }
''',
'''  | { type: 'add_offer'; offer: OfferDraft }
  | { type: 'change_offer'; before: OfferDraft; offer: OfferDraft }
  | { type: 'remove_offer'; offer: OfferDraft }
  | { type: 'set_schedule'; schedule: readonly ScheduleSlot[] }
''')

p.replace_once('packages/vendor-core/src/store.ts',
'''    case 'photo_uploaded': return { ...state, profilePhotoPath: action.path };
    case 'offers_saved':
      // Ignore a late answer for a list that has since changed length.
      return action.ids.length === state.offers.length ? { ...state, offers: state.offers.map((o, i) => ({ ...o, id: action.ids[i] ?? o.id })) } : state;
    case 'server_status': return { ...state, approval: action.approval, online: action.approval === 'approved' && action.online, notice: state.notice };
''',
'''    case 'photo_uploaded': return { ...state, profilePhotoPath: action.path };
    case 'offers_loaded':
      // The server decides about saved items (they may have changed elsewhere); drafts it has not seen yet stay.
      return { ...state, offers: [...action.offers, ...state.offers.filter((o) => o.id === undefined)] };
    case 'server_status': return { ...state, approval: action.approval, online: action.approval === 'approved' && action.online, notice: state.notice };
''')

p.replace_once('packages/vendor-core/src/store.ts',
'''    case 'add_offer': return { ...state, offers: [...state.offers, action.offer] };
    case 'toggle_offer':
      return { ...state, offers: state.offers.map((o, i) => (i === action.index ? { ...o, active: !o.active } : o)) };
    case 'remove_offer': return { ...state, offers: state.offers.filter((_, i) => i !== action.index) };
    case 'set_schedule': return { ...state, schedule: normalizeSlots(action.schedule) };
''',
'''    case 'add_offer': return { ...state, offers: [...state.offers, action.offer] };
    case 'change_offer': return { ...state, offers: state.offers.map((o) => (isSameOffer(o, action.before) ? action.offer : o)) };
    case 'remove_offer': return { ...state, offers: state.offers.filter((o) => !isSameOffer(o, action.offer)) };
    case 'set_schedule': return { ...state, schedule: normalizeSlots(action.schedule) };
''')

p.replace_once('readme.txt',
'''  == Unreleased (goes into the next major push) ==
  2026-12-29  Fix: the website could never reach the Edge Functions translate-text, translate-messages, translate-app-wording, billing-checkout, billing-refund and billing-set-price (the browser's OPTIONS pre-flight got 405 and there were no CORS headers, so Translate all said "Could not translate"); new supabase/functions/_shared/cors.ts, the six functions answer the pre-flight (patch 296). Redeploy the six functions.
''',
'''  == Unreleased (goes into the next major push) ==
  2026-12-30  Services and Products are separate (migration 0110, written; not yet applied to TEST; patch 299): two screens in the vendor app with Edit service, Edit product and Move to Products, two parts on the customer order screen and the website shop page. Products have Stock, no duration and need no time slot. Each item is saved on its own, so an old phone copy no longer undoes other changes.
  2026-12-30  Fix: products were always saved as services, so the Products filter found none; a removed item came back as hidden on a new phone; saving an item could undo stock sold meanwhile.
  2026-12-30  Fix: npm run typecheck failed on cors.test.ts (import with a .ts ending).
  2026-12-30  Plan: restaurants and supermarkets, Franchise control with Vendor rules, and the Kitchen / BackStore app added to docs/MASTER_PLAN.md with their names (not built yet).
  2026-12-29  Fix: the website could never reach the Edge Functions translate-text, translate-messages, translate-app-wording, billing-checkout, billing-refund and billing-set-price (the browser's OPTIONS pre-flight got 405 and there were no CORS headers, so Translate all said "Could not translate"); new supabase/functions/_shared/cors.ts, the six functions answer the pre-flight (patch 296). Redeploy the six functions.
''')

p.replace_once('scripts/check-docs.py',
'''
    for name in ["lelelolo-vendor", "lelelolo-driver", "lelelolo-customer"]:
        folder = ROOT.parent / name
''',
'''
    for name in ["lelelolo-vendor", "lelelolo-driver", "lelelolo-customer", "lelelolo-store"]:
        folder = ROOT.parent / name
''')

p.apply()

# The catalog screen is replaced by the Services and Products screens: move it to the backups (nothing is deleted).
old = ROOT / 'apps/vendor/app/catalog.tsx'
if old.exists():
    dest = p.bk / 'apps/vendor/app/catalog.tsx'
    dest.parent.mkdir(parents=True, exist_ok=True)
    old.rename(dest)
    print(f'moved apps/vendor/app/catalog.tsx to {dest}')

# Pointer files for the lelelolo-store folder, same as the other placeholder folders (only when the folder exists and is still empty).
store = ROOT.parent / 'lelelolo-store'
if store.is_dir() and not (store / 'CLAUDE.md').exists():
    (store / 'CLAUDE.md').write_text('''# lelelolo-store — placeholder folder, do not build here

All lelelolo code lives in ONE monorepo: ~/Desktop/lelelolo. The Kitchen / BackStore app is planned there as apps/store (no code yet,
see "Vendors of every kind, control levels and Kitchen / BackStore" in MASTER_PLAN section 7).
Open Claude Code in ~/Desktop/lelelolo for real work and do not create code in this folder.

If a session was started here by mistake: read ../lelelolo/CLAUDE.md, ../lelelolo/docs/STATUS.md and
../lelelolo/docs/MASTER_PLAN.md first, follow the rules in that CLAUDE.md, and work in ../lelelolo.

@../lelelolo/CLAUDE.md
''', encoding='utf-8')
    source = ROOT.parent / 'lelelolo-driver' / '.claude' / 'settings.json'
    if source.is_file():
        (store / '.claude').mkdir(exist_ok=True)
        (store / '.claude' / 'settings.json').write_text(source.read_text(encoding='utf-8'), encoding='utf-8')
    print('created the pointer files in lelelolo-store')
