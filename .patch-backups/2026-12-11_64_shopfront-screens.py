"""Phase 11 (screens): customer order screen (sections, sold out, pickup/delivery, coupon, follow), vendor Shop front screen, public web shop page.
Follows: the existing order screen and vendor profile screen; ToggleSwitch for on/off (rule 4); tokens only.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_64_shopfront-screens.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("2026-12-11_64_shopfront-screens")
O = "apps/customer/app/order/[vendorId].tsx"

p.replace_once(O, "  localMidnightMs, type TimeRange, type PaymentMethodValue,\n} from '@lelelolo/types';",
  "  localMidnightMs, fulfilLabel, fulfilments, sortBySection, type Fulfilment, type OfferFront, type SectionView, type TimeRange, type PaymentMethodValue,\n} from '@lelelolo/types';")
p.replace_once(O, "import { Button, Card, Screen, ToggleSwitch } from '@lelelolo/ui';\nimport type { BookingInfo, OfferView } from '@lelelolo/supabase';",
  "import { Button, Card, Screen, TextField, ToggleSwitch } from '@lelelolo/ui';\nimport type { BookingInfo } from '@lelelolo/supabase';")
p.replace_once(O, "  const [offers, setOffers] = useState<OfferView[] | null>(null);", "  const [offers, setOffers] = useState<OfferFront[] | null>(null);\n  const [sections, setSections] = useState<SectionView[]>([]);\n  const [fulfilment, setFulfilment] = useState<Fulfilment>('at_my_place');\n  const [coupon, setCoupon] = useState('');\n  const [following, setFollowing] = useState(false);\n  const [notifyOpen, setNotifyOpen] = useState(false);")
p.replace_once(O, "      const [o, b] = await Promise.all([apis.orders.listOffers(vendorId), apis.orders.getBookingInfo(vendorId)]);\n      if (!alive) return;",
  "      const [o, b, s, f] = await Promise.all([apis.shopFront.listOffers(vendorId), apis.orders.getBookingInfo(vendorId), apis.shopFront.listSections(vendorId), apis.shopFront.listFavourites()]);\n      if (!alive) return;\n      if (s.ok) setSections(s.data);\n      if (f.ok) { const mine = f.data.find((x) => x.vendorId === vendorId); setFollowing(!!mine); setNotifyOpen(mine?.notify ?? false); }")
p.replace_once(O, "  const chosen = (offers ?? []).filter((o) => (qty[o.id] ?? 0) > 0);", "  const shown = useMemo(() => sortBySection(offers ?? [], sections), [offers, sections]);\n  const chosen = (offers ?? []).filter((o) => (qty[o.id] ?? 0) > 0);")
p.replace_once(O, "      paymentMethod: payment,\n      location:", "      paymentMethod: payment,\n      fulfilment,\n      coupon: coupon.trim() === '' ? null : coupon.trim(),\n      location:")
p.replace_once(O, "  const place = async () => {", """  const follow = async (on: boolean, notify: boolean) => {
    if (!apis || !isUuid(vendorId)) return;
    const r = await apis.shopFront.setFavourite(vendorId, on, notify);
    if (r.ok) { setFollowing(on); setNotifyOpen(on && notify); } else setError(r.message);
  };

  const place = async () => {""")
p.replace_once(O, "      {offers && offers.length > 0 ? heading(t('c.place.chooseServices')) : null}\n      {(offers ?? []).map((o) => (",
  "      {offers && status === 'signed_in' ? (\n        <>\n          <ToggleSwitch label={t('shop.favourite')} value={following} onValueChange={(v) => { void follow(v, false); }} />\n          {following ? <ToggleSwitch label={t('shop.favourite.notify')} value={notifyOpen} onValueChange={(v) => { void follow(true, v); }} /> : null}\n        </>\n      ) : null}\n\n      {offers && offers.length > 0 ? heading(t('c.place.chooseServices')) : null}\n      {shown.map((o, i) => (")
p.replace_once(O, "          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{o.title}</Text>",
  "          {sections.find((s) => s.id === o.sectionId) && (i === 0 || shown[i - 1]?.sectionId !== o.sectionId) ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{sections.find((s) => s.id === o.sectionId)?.title}</Text> : null}\n          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{o.title}</Text>\n          {o.soldOut ? <Text style={{ color: colors.danger, fontSize: fontSizes.body }}>{t('shop.soldOut')}</Text> : o.stock !== null && o.stock <= 5 ? <Text style={{ color: colors.warning, fontSize: fontSizes.caption }}>{t('shop.left', { n: o.stock })}</Text> : null}")
p.replace_once(O, "<Button label=\"+\" variant=\"secondary\" onPress={() => setQuantity(o.id, (qty[o.id] ?? 0) + 1)} />", "<Button label=\"+\" variant=\"secondary\" disabled={o.soldOut} onPress={() => setQuantity(o.id, (qty[o.id] ?? 0) + 1)} />")
p.replace_once(O, "          {heading(t('c.place.payment'))}", """          {heading(t('shop.fulfil.title'))}
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {fulfilments.map((f) => <Button key={f} label={fulfilLabel[f]} variant={f === fulfilment ? 'primary' : 'secondary'} onPress={() => setFulfilment(f)} />)}
          </View>
          <TextField label={t('shop.coupon')} value={coupon} onChangeText={setCoupon} maxLength={16} />

          {heading(t('c.place.payment'))}""")

# vendor Shop front screen
FRONT = r'''import { useCallback, useEffect, useMemo, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { emptyCouponDraft, formatBaht, sortBySection, type CouponDraft, type CouponView, type OfferFront, type SectionView } from '@lelelolo/types';
import { Button, Card, Screen, TextField, ToggleSwitch, confirmAction } from '@lelelolo/ui';
import { useApis, useAuth } from '../src/state/AuthProvider';

const Heading = ({ text }: { text: string }) => <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{text}</Text>;

/** One offer: its section, how many are left, and the "available today" switch. */
const ItemEditor = ({ offer, sections, onSave }: { offer: OfferFront; sections: SectionView[]; onSave: (sectionId: string | null, stock: number | null, available: boolean) => Promise<string | null> }) => {
  const t = useT();
  const [sectionId, setSectionId] = useState<string | null>(offer.sectionId);
  const [stock, setStock] = useState(offer.stock === null ? '' : String(offer.stock));
  const [available, setAvailable] = useState(offer.available);
  const [message, setMessage] = useState<{ text: string; bad: boolean } | null>(null);
  const save = async () => {
    const n = stock.trim() === '' ? null : Number(stock);
    if (n !== null && (!Number.isInteger(n) || n < 0)) { setMessage({ text: t('shop.stock.hint'), bad: true }); return; }
    const problem = await onSave(sectionId, n, available);
    setMessage(problem ? { text: problem, bad: true } : { text: t('shop.saved'), bad: false });
  };
  return (
    <Card>
      <Text style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '600' }}>{offer.title} · {formatBaht(offer.priceMinor)}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        <Button label={t('shop.sections.none')} variant={sectionId === null ? 'primary' : 'secondary'} onPress={() => setSectionId(null)} />
        {sections.map((s) => <Button key={s.id} label={s.title} variant={sectionId === s.id ? 'primary' : 'secondary'} onPress={() => setSectionId(s.id)} />)}
      </View>
      <TextField label={t('shop.stock')} value={stock} onChangeText={setStock} keyboardType="number-pad" placeholder={t('shop.stock.hint')} maxLength={5} />
      <ToggleSwitch label={t('shop.available')} value={available} onValueChange={setAvailable} />
      <Button label={t('shop.saveItem')} variant="secondary" onPress={() => { void save(); }} />
      {message ? <Text accessibilityLiveRegion="polite" style={{ color: message.bad ? colors.danger : colors.textMuted, fontSize: fontSizes.caption }}>{message.text}</Text> : null}
    </Card>
  );
};

export default function ShopFront() {
  const t = useT();
  const apis = useApis();
  const { userId } = useAuth();
  const [description, setDescription] = useState('');
  const [address, setAddress] = useState('');
  const [comesToYou, setComesToYou] = useState(true);
  const [sections, setSections] = useState<SectionView[]>([]);
  const [offers, setOffers] = useState<OfferFront[]>([]);
  const [coupons, setCoupons] = useState<CouponView[]>([]);
  const [newSection, setNewSection] = useState('');
  const [draft, setDraft] = useState<CouponDraft>(emptyCouponDraft);
  const [info, setInfo] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!apis || !userId) return;
    const [f, s, o, c] = await Promise.all([apis.shopFront.getFront(userId), apis.shopFront.listSections(userId), apis.shopFront.listOffers(userId), apis.shopFront.listCoupons()]);
    if (f.ok) { setDescription(f.data.description); setAddress(f.data.address); setComesToYou(f.data.comesToYou); }
    if (s.ok) setSections(s.data);
    if (o.ok) setOffers(o.data);
    if (c.ok) setCoupons(c.data);
    const bad = [f, s, o, c].find((r) => !r.ok);
    setError(bad && !bad.ok ? bad.message : null);
  }, [apis, userId]);
  useEffect(() => { void load(); }, [load]);

  const act = async (job: Promise<{ ok: boolean; message?: string }>, after?: () => void) => {
    setInfo(null); setError(null);
    const r = await job;
    if (r.ok) { after?.(); setInfo(t('shop.saved')); await load(); } else setError(r.message ?? null);
  };
  const ordered = useMemo(() => sortBySection(offers, sections), [offers, sections]);
  if (!apis) return <Screen><Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('common.loading')}</Text></Screen>;

  return (
    <Screen scroll>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {info ? <Text accessibilityLiveRegion="polite" style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{info}</Text> : null}

      <Heading text={t('shop.about')} />
      <Card>
        <TextField label={t('shop.description')} value={description} onChangeText={setDescription} multiline maxLength={600} />
        <TextField label={t('shop.address')} value={address} onChangeText={setAddress} maxLength={200} />
        <ToggleSwitch label={t('shop.comesToYou')} value={comesToYou} onValueChange={setComesToYou} />
        <Button label={t('shop.saveFront')} onPress={() => { void act(apis.shopFront.updateFront(description, address, comesToYou)); }} />
      </Card>

      <Heading text={t('shop.sections')} />
      <Card>
        {sections.map((s, i) => (
          <View key={s.id} style={{ gap: spacing.sm }}>
            <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{s.title}</Text>
            <Button label={t('shop.sections.delete')} variant="secondary" onPress={() => { void (async () => { if (await confirmAction(t('shop.sections.delete'), s.title, t('shop.sections.delete'))) await act(apis.shopFront.deleteSection(s.id)); })(); }} />
            {i < sections.length - 1 ? null : null}
          </View>
        ))}
        <TextField label={t('shop.sections.new')} value={newSection} onChangeText={setNewSection} maxLength={60} />
        <Button label={t('shop.sections.add')} variant="secondary" onPress={() => { void act(apis.shopFront.saveSection(null, newSection, sections.length), () => setNewSection('')); }} />
      </Card>

      <Heading text={t('shop.items')} />
      {ordered.map((o) => (
        <ItemEditor key={`${o.id}-${o.sectionId}-${o.stock}-${o.available}`} offer={o} sections={sections}
          onSave={async (sectionId, stock, available) => { const r = await apis.shopFront.setOfferFront(o.id, sectionId, stock, available); if (r.ok) await load(); return r.ok ? null : r.message; }} />
      ))}

      <Heading text={t('shop.coupons')} />
      <Card>
        {coupons.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('shop.coupons.none')}</Text> : coupons.map((c) => (
          <View key={c.id} style={{ gap: spacing.xs }}>
            <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('shop.coupons.line', { code: c.code, what: c.percentOff !== null ? t('shop.coupons.pct', { n: c.percentOff }) : t('shop.coupons.baht', { n: (c.amountOffMinor ?? 0) / 100 }), used: c.usedCount })}</Text>
            <ToggleSwitch label={t('shop.coupons.on')} value={c.active} onValueChange={(on) => {
              const kind = c.percentOff !== null ? 'percent' : 'amount';
              void act(apis.shopFront.saveCoupon(c.id, { code: c.code, kind, value: String(c.percentOff ?? (c.amountOffMinor ?? 0) / 100), minTotalBaht: String(c.minTotalMinor / 100), maxUses: c.maxUses === null ? '' : String(c.maxUses) }, on));
            }} />
          </View>
        ))}
        <TextField label={t('shop.coupons.code')} value={draft.code} onChangeText={(v) => setDraft({ ...draft, code: v.toUpperCase() })} maxLength={16} />
        <View style={{ flexDirection: 'row', gap: spacing.sm }}>
          <Button label={t('shop.coupons.percent')} variant={draft.kind === 'percent' ? 'primary' : 'secondary'} onPress={() => setDraft({ ...draft, kind: 'percent' })} />
          <Button label={t('shop.coupons.amount')} variant={draft.kind === 'amount' ? 'primary' : 'secondary'} onPress={() => setDraft({ ...draft, kind: 'amount' })} />
        </View>
        <TextField label={t('shop.coupons.value')} value={draft.value} onChangeText={(v) => setDraft({ ...draft, value: v })} keyboardType="number-pad" maxLength={6} />
        <TextField label={t('shop.coupons.min')} value={draft.minTotalBaht} onChangeText={(v) => setDraft({ ...draft, minTotalBaht: v })} keyboardType="number-pad" maxLength={6} />
        <TextField label={t('shop.coupons.max')} value={draft.maxUses} onChangeText={(v) => setDraft({ ...draft, maxUses: v })} keyboardType="number-pad" maxLength={5} />
        <Button label={t('shop.coupons.add')} onPress={() => { void act(apis.shopFront.saveCoupon(null, draft), () => setDraft(emptyCouponDraft)); }} />
      </Card>
    </Screen>
  );
}
'''.replace("            {i < sections.length - 1 ? null : null}\n","").replace("sections.map((s, i) =>","sections.map((s) =>")
p.create("apps/vendor/app/shopfront.tsx", FRONT)
p.replace_once("apps/vendor/app/_layout.tsx", """          <Stack.Screen name="settings" options={{ title: t('plat.settings') }} />""", """          <Stack.Screen name="settings" options={{ title: t('plat.settings') }} />
          <Stack.Screen name="shopfront" options={{ title: t('shop.front.title') }} />""")
p.replace_once("apps/vendor/app/index.tsx", "        <Button label={t('vh.shopProfile')} variant=\"secondary\" onPress={() => router.push('/profile')} />\n", "        <Button label={t('vh.shopProfile')} variant=\"secondary\" onPress={() => router.push('/profile')} />\n        <Button label={t('shop.front.title')} variant=\"secondary\" onPress={() => router.push('/shopfront')} />\n")

# public web shop page
SHOP = r'''"use client";

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import { PublicShopSchema, formatBaht, type PublicShop } from '@lelelolo/types';
import { getClient } from '../../../lib/supabase';
import { H1, H2, Muted, Stack, Card, Notice } from '../../../components/ui';

const DAY = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

/** The public face of a shop: anyone can open it without signing in. Orders are placed in the app. */
export default function ShopPage() {
  const { id } = useParams<{ id: string }>();
  const [shop, setShop] = useState<PublicShop | null | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const client = getClient();
    if (!client) { setError('This website is not connected to the database yet.'); return; }
    void client.rpc('public_shop', { p_vendor: id }).then(({ data, error: e }) => {
      if (e) { setError('The shop could not be loaded.'); return; }
      if (data === null) { setShop(null); return; }
      const parsed = PublicShopSchema.safeParse(data);
      if (parsed.success) setShop(parsed.data); else setError('The shop could not be loaded.');
    });
  }, [id]);

  if (error) return <Notice kind="error">{error}</Notice>;
  if (shop === undefined) return <Muted>Loading…</Muted>;
  if (shop === null) return <Notice kind="error">This shop was not found.</Notice>;

  const groups = [...shop.sections.map((s) => ({ key: s.id, title: s.title, items: shop.offers.filter((o) => o.section_id === s.id) })),
    { key: 'other', title: shop.sections.length > 0 ? 'Other' : 'Services and products', items: shop.offers.filter((o) => !shop.sections.some((s) => s.id === o.section_id)) }].filter((g) => g.items.length > 0);
  return (
    <Stack>
      <H1>{shop.shop_name}</H1>
      <Muted>{shop.rating && shop.rating.average !== null ? `Rated ${shop.rating.average} out of 5 by ${shop.rating.count} customers` : 'No reviews yet'} · {shop.online ? 'Open now' : 'Closed right now'}</Muted>
      {shop.description ? <p>{shop.description}</p> : null}
      <Muted>{shop.comes_to_you ? 'Comes to you.' : 'Visit the shop.'}{shop.address ? ` Address: ${shop.address}` : ''}</Muted>
      {groups.map((g) => (
        <Card key={g.key}>
          <H2>{g.title}</H2>
          {g.items.map((o) => <div key={o.id}>{o.title} · {formatBaht(o.price_minor)}{o.sold_out ? ' (sold out)' : ''}</div>)}
        </Card>
      ))}
      <Card>
        <H2>Opening hours</H2>
        {shop.schedule.length === 0 ? <Muted>Not set yet.</Muted> : [...shop.schedule].sort((a, b) => a.weekday - b.weekday).map((s, i) => <div key={i}>{DAY[s.weekday]} {s.start} to {s.end}</div>)}
      </Card>
      <Muted>To order, open the lelelolo app and search for this shop.</Muted>
    </Stack>
  );
}
'''
p.create("apps/web/src/app/shop/[id]/page.tsx", SHOP)
p.finish()
print("\n".join(p.notes))
