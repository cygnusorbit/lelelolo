import { useCallback, useEffect, useMemo, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';
import { currencyLabel, emptyCouponDraft, formatMoney, minorToPlain, sortBySection, type CouponDraft, type CouponView, type OfferFront, type SectionView } from '@lelelolo/types';
import { Button, Card, Chip, confirmAction, H2, Screen, TextField, ToggleSwitch } from '@lelelolo/ui';
import { ShopColour } from '../src/components/ShopColour';
import { ShopImages } from '../src/components/ShopImages';
import { useApis, useAuth } from '../src/state/AuthProvider';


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
      <Text style={{ ...nativeText.h3 }}>{offer.title} · {formatMoney(offer.priceMinor)}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        <Chip label={t('shop.sections.none')} selected={sectionId === null} onPress={() => setSectionId(null)} />
        {sections.map((s) => <Chip key={s.id} label={s.title} selected={sectionId === s.id} onPress={() => setSectionId(s.id)} />)}
      </View>
      <TextField kind="integer" label={t('shop.stock')} value={stock} onChangeText={setStock} keyboardType="number-pad" placeholder={t('shop.stock.hint')} maxLength={5} />
      <ToggleSwitch label={t('shop.available')} value={available} onValueChange={setAvailable} />
      <Button label={t('shop.saveItem')} variant="secondary" onPress={() => { void save(); }} />
      {message ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.caption, color: message.bad ? colors.danger : colors.textMuted }}>{message.text}</Text> : null}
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
  if (!apis) return <Screen><Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text></Screen>;

  return (
    <Screen scroll>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {info ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.bodyMuted }}>{info}</Text> : null}

      <H2>{t('shop.images')}</H2>
      <ShopImages />
      <H2>{t('plan.title')}</H2>
      <ShopColour />

      <H2>{t('shop.about')}</H2>
      <Card>
        <TextField label={t('shop.description')} value={description} onChangeText={setDescription} multiline maxLength={600} />
        <TextField label={t('shop.address')} value={address} onChangeText={setAddress} maxLength={200} />
        <ToggleSwitch label={t('shop.comesToYou')} value={comesToYou} onValueChange={setComesToYou} />
        <Button label={t('shop.saveFront')} onPress={() => { void act(apis.shopFront.updateFront(description, address, comesToYou)); }} />
      </Card>

      <H2>{t('shop.sections')}</H2>
      <Card>
        {sections.map((s) => (
          <View key={s.id} style={{ gap: spacing.sm }}>
            <Text style={{ ...nativeText.body }}>{s.title}</Text>
            <Button label={t('shop.sections.delete')} variant="secondary" onPress={() => { void (async () => { if (await confirmAction(t('shop.sections.delete'), s.title, t('shop.sections.delete'))) await act(apis.shopFront.deleteSection(s.id)); })(); }} />
          </View>
        ))}
        <TextField label={t('shop.sections.new')} value={newSection} onChangeText={setNewSection} maxLength={60} />
        <Button label={t('shop.sections.add')} variant="secondary" onPress={() => { void act(apis.shopFront.saveSection(null, newSection, sections.length), () => setNewSection('')); }} />
      </Card>

      <H2>{t('shop.items')}</H2>
      {ordered.map((o) => (
        <ItemEditor key={`${o.id}-${o.sectionId}-${o.stock}-${o.available}`} offer={o} sections={sections}
          onSave={async (sectionId, stock, available) => { const r = await apis.shopFront.setOfferFront(o.id, sectionId, stock, available); if (r.ok) await load(); return r.ok ? null : r.message; }} />
      ))}

      <H2>{t('shop.coupons')}</H2>
      <Card>
        {coupons.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t('shop.coupons.none')}</Text> : coupons.map((c) => (
          <View key={c.id} style={{ gap: spacing.xs }}>
            <Text style={{ ...nativeText.body }}>{t('shop.coupons.line', { code: c.code, what: c.percentOff !== null ? t('shop.coupons.pct', { n: c.percentOff }) : t('shop.coupons.money', { amount: formatMoney(c.amountOffMinor ?? 0) }), used: c.usedCount })}</Text>
            <ToggleSwitch label={t('shop.coupons.on')} value={c.active} onValueChange={(on) => {
              const kind = c.percentOff !== null ? 'percent' : 'amount';
              void act(apis.shopFront.saveCoupon(c.id, { code: c.code, kind, value: String(c.percentOff ?? minorToPlain(c.amountOffMinor ?? 0)), minTotalMajor: minorToPlain(c.minTotalMinor), maxUses: c.maxUses === null ? '' : String(c.maxUses) }, on));
            }} />
          </View>
        ))}
        <TextField label={t('shop.coupons.code')} value={draft.code} onChangeText={(v) => setDraft({ ...draft, code: v.toUpperCase() })} maxLength={16} />
        <View style={{ flexDirection: 'row', gap: spacing.sm }}>
          <Chip label={t('shop.coupons.percent')} selected={draft.kind === 'percent'} onPress={() => setDraft({ ...draft, kind: 'percent' })} />
          <Chip label={t('shop.coupons.amount', { currency: currencyLabel() })} selected={draft.kind === 'amount'} onPress={() => setDraft({ ...draft, kind: 'amount' })} />
        </View>
        <TextField label={t('shop.coupons.value')} value={draft.value} onChangeText={(v) => setDraft({ ...draft, value: v })} keyboardType="number-pad" maxLength={6} />
        <TextField kind="integer" label={t('shop.coupons.min', { currency: currencyLabel() })} value={draft.minTotalMajor} onChangeText={(v) => setDraft({ ...draft, minTotalMajor: v })} keyboardType="number-pad" maxLength={6} />
        <TextField kind="integer" label={t('shop.coupons.max')} value={draft.maxUses} onChangeText={(v) => setDraft({ ...draft, maxUses: v })} keyboardType="number-pad" maxLength={5} />
        <Button label={t('shop.coupons.add')} onPress={() => { void act(apis.shopFront.saveCoupon(null, draft), () => setDraft(emptyCouponDraft)); }} />
      </Card>
    </Screen>
  );
}
