"""Patch 303 - Shop currency (migration 0111), Delivery fee, Minimum order and Options (migration 0112); plan, status, changelog and checklist.
Follows docs/MASTER_PLAN.md: "Vendors of every kind, control levels" and Prices (changed by the user 2026-12-30).
The two migrations are only written, not applied.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-30_303_currency_delivery_options.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('303_currency_delivery_options')

p.create('apps/customer/src/components/OptionsSheet.tsx', '''import { useState } from 'react';
import { Modal, ScrollView, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { choicesComplete, extrasMinor, formatMoney, pickChoice, type OfferFront } from '@lelelolo/types';
import { BottomSheet, Button, Chip, TranslatedText } from '@lelelolo/ui';

/** Choose the options of one item: Pick one groups must be answered, Pick several groups may stay empty. Shows the price with the choices. */
export const OptionsSheet = ({ item, onAdd, onClose }: { item: OfferFront; onAdd: (choiceIds: string[]) => void; onClose: () => void }) => {
  const t = useT();
  const [picked, setPicked] = useState<string[]>([]);
  return (
    <Modal visible transparent animationType="slide" onRequestClose={onClose}>
      <BottomSheet title={t('opt.choose')} closeLabel={t('common.cancel')} onClose={onClose} height="75%">
        <ScrollView contentContainerStyle={{ padding: spacing.lg, gap: spacing.md }}>
          <TranslatedText style={{ ...nativeText.h2 }} text={item.title} />
          {item.options.map((g) => (
            <View key={g.id ?? g.title} style={{ gap: spacing.sm }}>
              <Text style={{ ...nativeText.h3 }}>{g.title}</Text>
              <Text style={{ ...nativeText.caption }}>{t(g.pick === 'one' ? 'opt.one' : 'opt.several')}</Text>
              <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
                {g.choices.map((c) => {
                  const id = c.id;
                  if (id === undefined) return null;
                  return <Chip key={id} label={c.extraMinor > 0 ? `${c.title} +${formatMoney(c.extraMinor, item.currency)}` : c.title} disabled={!c.available} selected={picked.includes(id)} onPress={() => setPicked((p) => pickChoice(g, id, p))} />;
                })}
              </View>
            </View>
          ))}
          <Text style={{ ...nativeText.h1 }}>{formatMoney(item.payMinor + extrasMinor(item.options, picked), item.currency)}</Text>
          <Button label={t('opt.add')} disabled={!choicesComplete(item.options, picked)} onPress={() => onAdd(picked)} />
        </ScrollView>
      </BottomSheet>
    </Modal>
  );
};
''')

p.create('apps/vendor/app/currency.tsx', '''import { useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, spacing } from '@lelelolo/tokens';
import { currencyName } from '@lelelolo/types';
import { Card, Chip, confirmAction, Screen } from '@lelelolo/ui';
import { useVendor } from '../src/state/VendorProvider';

/** Shop currency: the one currency of every price, coupon and fee of this shop, picked from the ones the Master offers in the Country (when the franchise allows it). */
export default function ShopCurrencyScreen() {
  const t = useT();
  const { sync } = useVendor();
  const shop = sync.shopCurrency;
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ text: string; bad: boolean } | null>(null);
  if (!shop) return <Screen><Text style={{ ...nativeText.bodyMuted }}>{t(sync.enabled ? 'common.loading' : 'err.signInFirst')}</Text></Screen>;

  const pick = async (currency: string) => {
    if (busy || currency === shop.currency) return;
    if (!(await confirmAction(t('cur.ask', { currency: currencyName(currency) }), t('cur.ask.help'), t('cur.change')))) return;
    setBusy(true); setMessage(null);
    const problem = await sync.changeCurrency(currency);
    setBusy(false);
    setMessage(problem ? { text: problem, bad: true } : { text: t('cur.changed'), bad: false });
  };
  return (
    <Screen scroll>
      <Card>
        <Text style={{ ...nativeText.h1 }}>{currencyName(shop.currency)}</Text>
        <Text style={{ ...nativeText.bodyMuted }}>{t('cur.help')}</Text>
        {!shop.mayChange ? <Text style={{ ...nativeText.label }}>{t('cur.locked')}</Text> : shop.offered.length > 1 ? (
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {shop.offered.map((c) => <Chip key={c} label={currencyName(c)} selected={c === shop.currency} onPress={() => { void pick(c); }} />)}
          </View>
        ) : null}
        {message ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.body, color: message.bad ? colors.danger : colors.text }}>{message.text}</Text> : null}
      </Card>
    </Screen>
  );
}
''')

p.create('apps/vendor/app/delivery.tsx', '''import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, spacing } from '@lelelolo/tokens';
import { deliveryFacts, deliveryModes, emptyDeliveryDraft, readDeliveryDraft, toDeliveryDraft, type DeliveryDraft } from '@lelelolo/types';
import type { MyDelivery } from '@lelelolo/supabase';
import { Button, Card, Chip, Screen, TextField } from '@lelelolo/ui';
import { useApis } from '../src/state/AuthProvider';

/** Delivery fee: a Fixed fee or By distance, with Free delivery over, a Delivery distance limit and a Minimum order. Read only when the franchise sets it. */
export default function DeliveryFeeScreen() {
  const t = useT();
  const apis = useApis();
  const [mine, setMine] = useState<MyDelivery | null>(null);
  const [draft, setDraft] = useState<DeliveryDraft>(emptyDeliveryDraft);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ text: string; bad: boolean } | null>(null);

  const load = useCallback(async () => {
    if (!apis) return;
    const r = await apis.delivery.mine();
    if (!r.ok) { setMessage({ text: r.message, bad: true }); return; }
    setMine(r.data);
    if (r.data) setDraft(toDeliveryDraft(r.data.settings, r.data.currency));
  }, [apis]);
  useFocusEffect(useCallback(() => { void load(); }, [load]));

  if (!mine) return <Screen><Text style={{ ...nativeText.bodyMuted }}>{message?.text ?? t(apis ? 'common.loading' : 'err.signInFirst')}</Text></Screen>;
  const currency = mine.currency;
  const stale = mine.settings !== null && mine.settings.currency !== currency;
  const save = async () => {
    if (!apis) return;
    const read = readDeliveryDraft(draft, currency);
    if (!read.ok) { setMessage({ text: t(read.problem), bad: true }); return; }
    setBusy(true); setMessage(null);
    const r = await apis.delivery.save(read.settings);
    setBusy(false);
    if (r.ok) await load();
    setMessage(r.ok ? { text: t('dlv.saved'), bad: false } : { text: r.message, bad: true });
  };
  const money = (label: string, key: 'fee' | 'perKm' | 'freeOver' | 'minOrder') => (
    <TextField kind="money" currency={currency} label={label} value={draft[key]} onChangeText={(v) => setDraft({ ...draft, [key]: v })} keyboardType="decimal-pad" />
  );
  return (
    <Screen scroll>
      <Card>
        <Text style={{ ...nativeText.bodyMuted }}>{t('dlv.help')}</Text>
        {stale ? <Text style={{ ...nativeText.error }}>{t('dlv.retype')}</Text>
          : mine.settings === null ? <Text style={{ ...nativeText.body }}>{t('dlv.notSet')}</Text>
            : deliveryFacts(mine.settings).map((f) => <Text key={f} style={{ ...nativeText.body }}>{f}</Text>)}
        {!mine.mayChange ? <Text style={{ ...nativeText.label }}>{t('cur.locked')}</Text> : null}
      </Card>
      {mine.mayChange ? (
        <Card>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {deliveryModes.map((m) => <Chip key={m} label={t(m === 'fixed' ? 'dlv.fixed' : 'dlv.distance')} selected={draft.mode === m} onPress={() => setDraft({ ...draft, mode: m })} />)}
          </View>
          {draft.mode === 'distance' && !mine.hasLocation ? <Text style={{ ...nativeText.error }}>{t('err.shopLocationFirst')}</Text> : null}
          {money(t(draft.mode === 'fixed' ? 'dlv.fee' : 'dlv.start', { currency }), 'fee')}
          {draft.mode === 'distance' ? money(t('dlv.perKm', { currency }), 'perKm') : null}
          {draft.mode === 'distance' ? <Text style={{ ...nativeText.caption }}>{t('dlv.perKm.help')}</Text> : null}
          {money(t('dlv.freeOver', { currency }), 'freeOver')}
          <TextField label={t('dlv.limit')} value={draft.limitKm} onChangeText={(v) => setDraft({ ...draft, limitKm: v.replace(/[^0-9.]/g, '') })} keyboardType="decimal-pad" maxLength={5} />
          {money(t('dlv.min', { currency }), 'minOrder')}
          <Button label={t('dlv.save')} disabled={busy} onPress={() => { void save(); }} />
        </Card>
      ) : null}
      {message ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.body, color: message.bad ? colors.danger : colors.text }}>{message.text}</Text> : null}
    </Screen>
  );
}
''')

p.create('apps/vendor/src/components/OptionsEditor.tsx', '''import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { currencyLabel, emptyChoice, emptyGroup, MAX_OPTION_CHOICES, MAX_OPTION_GROUPS, optionPicks, type ChoiceDraft, type GroupDraft } from '@lelelolo/types';
import { Button, Card, Chip, TextField, ToggleSwitch } from '@lelelolo/ui';

type Props = { groups: readonly GroupDraft[]; currency: string | null; disabled: boolean; onChange: (groups: GroupDraft[]) => void };

/** Options of one item: groups of choices (Pick one or Pick several), each choice with its own extra price. */
export const OptionsEditor = ({ groups, currency, disabled, onChange }: Props) => {
  const t = useT();
  const setGroup = (gi: number, next: Partial<GroupDraft>) => onChange(groups.map((g, i) => (i === gi ? { ...g, ...next } : g)));
  const setChoice = (gi: number, ci: number, next: Partial<ChoiceDraft>) => setGroup(gi, { choices: (groups[gi]?.choices ?? []).map((c, i) => (i === ci ? { ...c, ...next } : c)) });
  return (
    <View style={{ gap: spacing.md }}>
      <Text style={{ ...nativeText.h3 }}>{t('opt.title')}</Text>
      <Text style={{ ...nativeText.caption }}>{t('opt.help')}</Text>
      {groups.map((g, gi) => (
        <Card key={gi}>
          <TextField label={t('opt.group')} value={g.title} onChangeText={(title) => setGroup(gi, { title })} maxLength={60} />
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {optionPicks.map((p) => <Chip key={p} label={t(p === 'one' ? 'opt.one' : 'opt.several')} selected={g.pick === p} onPress={() => setGroup(gi, { pick: p })} />)}
          </View>
          {g.choices.map((c, ci) => (
            <View key={ci} style={{ gap: spacing.sm }}>
              <TextField label={t('opt.choice', { n: ci + 1 })} value={c.title} onChangeText={(title) => setChoice(gi, ci, { title })} maxLength={60} />
              <TextField kind="money" currency={currency ?? undefined} label={t('opt.extra', { currency: currencyLabel(currency) })} value={c.extra} onChangeText={(extra) => setChoice(gi, ci, { extra })} keyboardType="decimal-pad" />
              <ToggleSwitch label={t('opt.available')} value={c.available} onValueChange={(available) => setChoice(gi, ci, { available })} />
              {g.choices.length > 1 ? <Button label={t('opt.removeChoice')} variant="secondary" disabled={disabled} onPress={() => setGroup(gi, { choices: g.choices.filter((_, i) => i !== ci) })} /> : null}
            </View>
          ))}
          {g.choices.length < MAX_OPTION_CHOICES ? <Button label={t('opt.addChoice')} variant="secondary" disabled={disabled} onPress={() => setGroup(gi, { choices: [...g.choices, emptyChoice] })} /> : null}
          <Button label={t('opt.removeGroup')} variant="secondary" disabled={disabled} onPress={() => onChange(groups.filter((_, i) => i !== gi))} />
        </Card>
      ))}
      {groups.length < MAX_OPTION_GROUPS ? <Button label={t('opt.addGroup')} variant="secondary" disabled={disabled} onPress={() => onChange([...groups, emptyGroup])} /> : null}
    </View>
  );
};
''')

p.create('apps/web/src/app/franchise/vendor-rules/page.tsx', ''''use client';
import { useEffect, useState } from 'react';
import { currencyName, deliveryFacts, deliveryPayload, DeliveryRowSchema, emptyDeliveryDraft, readDeliveryDraft, toDeliveryDraft, toDeliverySettings, type DeliveryDraft } from '@lelelolo/types';
import { translate } from '@lelelolo/i18n';
import { DeliveryForm } from '../../../components/DeliveryForm';
import { Shell } from '../../../components/Shell';
import { Button, Card, Muted, Notice, Row, Select, Switch } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useFranchisePick } from '../../../lib/useFranchisePick';
import { useAction, useLoad } from '../../../lib/useLoad';

type Rules = { default_currency: string | null; vendors_may_change_currency: boolean; vendors_may_change_delivery: boolean };
type Offered = { currency: string; is_default: boolean };
type Shop = { id: string; shop_name: string; currency: string };
const notConnected = { data: null, error: { message: 'not connected' } };

/** Vendor rules: what a franchise decides for its vendors and what they may change themselves. The Master picks a franchise and can always override. */
export default function VendorRules() {
  const client = getClient();
  const { franchiseId, picker } = useFranchisePick();
  const rulesAction = useAction();
  const shopAction = useAction();
  const ready = franchiseId !== null;
  const rules = useLoad<Rules>(async () => (client ? client.from('franchises').select('default_currency, vendors_may_change_currency, vendors_may_change_delivery').eq('id', franchiseId).single() : notConnected), ready, franchiseId);
  const offered = useLoad<Offered[]>(async () => (client ? client.rpc('currencies_for_franchise', { p_franchise: franchiseId }) : notConnected), ready, franchiseId);
  const shops = useLoad<Shop[]>(async () => (client ? client.from('vendors').select('id, shop_name, currency').eq('franchise_id', franchiseId).order('shop_name').limit(500) : notConnected), ready, franchiseId);
  const fees = useLoad<unknown[]>(async () => (client ? client.from('franchise_delivery').select('*').eq('franchise_id', franchiseId) : notConnected), ready, franchiseId);
  const feeAction = useAction();
  const [problem, setProblem] = useState<{ where: 'all' | 'shop'; text: string } | null>(null);
  const [mayFee, setMayFee] = useState(true);
  const [feeCurrency, setFeeCurrency] = useState('');
  const [fee, setFee] = useState<DeliveryDraft>(emptyDeliveryDraft);
  const [shopFee, setShopFee] = useState<DeliveryDraft>(emptyDeliveryDraft);
  const [currency, setCurrency] = useState('');
  const [may, setMay] = useState(true);
  const [shopId, setShopId] = useState('');
  const [shopCurrency, setShopCurrency] = useState('');
  useEffect(() => { if (rules.data) { setCurrency(rules.data.default_currency ?? ''); setMay(rules.data.vendors_may_change_currency); setMayFee(rules.data.vendors_may_change_delivery); } }, [rules.data]);
  useEffect(() => { setShopId(''); setShopCurrency(''); setFeeCurrency(''); }, [franchiseId]);

  const own = offered.data?.find((o) => o.is_default)?.currency;
  const feeFor = feeCurrency || currency || own || ''; // the currency the "all vendors" fee is typed in
  const saved = DeliveryRowSchema.array().safeParse(fees.data ?? []);
  const savedFee = saved.success ? saved.data.find((f) => f.currency === feeFor) : undefined;
  const savedKey = savedFee ? JSON.stringify(savedFee) : '';
  useEffect(() => { setFee(savedKey === '' ? emptyDeliveryDraft : toDeliveryDraft(toDeliverySettings(DeliveryRowSchema.parse(JSON.parse(savedKey))), feeFor)); }, [savedKey, feeFor]);
  const choices = (offered.data ?? []).map((o) => ({ value: o.currency, label: currencyName(o.currency) }));
  const shop = shops.data?.find((s) => s.id === shopId) ?? null;
  const save = () => rulesAction.run(async () => (client && franchiseId ? client.rpc('set_franchise_currency', { p_franchise: franchiseId, p_currency: currency === '' ? null : currency, p_vendors_may: may }) : { error: { message: 'not connected' } }), 'Vendor rules saved', rules.reload);
  const change = async () => {
    if (!client || !shop || !window.confirm(`Change ${shop.shop_name || 'this shop'} from ${shop.currency} to ${shopCurrency}? Prices are not converted: its items are hidden until each new price is typed. The vendor gets a message.`)) return;
    await shopAction.run(async () => client.rpc('set_shop_currency', { p_currency: shopCurrency, p_vendor: shop.id }), 'Shop currency changed', shops.reload);
    setShopFee(emptyDeliveryDraft); // its amounts were in the old currency
  };

  const saveMayFee = (next: boolean) => { setMayFee(next); void feeAction.run(async () => (client && franchiseId ? client.rpc('set_vendors_may_change_delivery', { p_franchise: franchiseId, p_may: next }) : { error: { message: 'not connected' } }), 'Vendor rules saved', rules.reload); };
  const saveFeeForAll = async () => {
    const read = readDeliveryDraft(fee, feeFor);
    setProblem(read.ok ? null : { where: 'all', text: translate(read.problem) });
    if (!read.ok) return;
    if (!client || !franchiseId || !window.confirm(`Use this delivery fee for every shop that uses ${feeFor}, and for new ones? It replaces what those vendors set themselves.`)) return;
    await feeAction.run(async () => client.rpc('set_franchise_delivery', { p_franchise: franchiseId, p_delivery: deliveryPayload(read.settings) }), 'Delivery fee saved for all vendors', fees.reload);
  };
  /** Opens a shop with the delivery fee it has now. */
  const openShop = async (id: string) => {
    setShopId(id); setShopFee(emptyDeliveryDraft);
    const s = shops.data?.find((x) => x.id === id);
    setShopCurrency(s?.currency ?? '');
    if (!client || !s) return;
    const { data } = await client.from('shop_delivery').select('*').eq('vendor_id', id).maybeSingle();
    const row = DeliveryRowSchema.safeParse(data);
    if (row.success) setShopFee(toDeliveryDraft(toDeliverySettings(row.data), s.currency));
  };
  const saveShopFee = async () => {
    if (!client || !shop) return;
    const read = readDeliveryDraft(shopFee, shop.currency);
    setProblem(read.ok ? null : { where: 'shop', text: translate(read.problem) });
    if (!read.ok) return;
    await shopAction.run(async () => client.rpc('set_shop_delivery', { p_delivery: deliveryPayload(read.settings), p_vendor: shop.id }), 'Delivery fee saved', async () => undefined);
  };

  return (
    <Shell area="franchise" title="Vendor rules">
      {picker}
      <Card title="Shop currency">
        <Muted>New shops start with this currency. The Master decides which currencies a country offers.</Muted>
        {rules.error ?? offered.error ? <Notice kind="error">{rules.error ?? offered.error}</Notice> : null}
        {rulesAction.message ? <Notice kind={rulesAction.message.kind}>{rulesAction.message.text}</Notice> : null}
        <Select label="Default for new shops" value={currency} onChange={setCurrency} options={[{ value: '', label: own ? `Same as the country (${currencyName(own)})` : 'Same as the country' }, ...choices]} />
        <Switch label="Vendor may change currency" value={may} onChange={setMay} />
        <Row><Button label="Save rules" disabled={rulesAction.busy || !ready || !rules.data} onClick={() => { void save(); }} /></Row>
      </Card>
      <Card title="Delivery fee">
        <Muted>One delivery fee and minimum order for all vendors that use the same currency. New shops start with it.</Muted>
        {fees.error ? <Notice kind="error">{fees.error}</Notice> : null}
        {feeAction.message ? <Notice kind={feeAction.message.kind}>{feeAction.message.text}</Notice> : null}
        <Switch label="Vendor may change delivery fee" value={mayFee} disabled={feeAction.busy || !rules.data} onChange={saveMayFee} />
        {choices.length > 1 ? <Select label="Shops that use" value={feeFor} onChange={setFeeCurrency} options={choices} /> : null}
        <Muted>{savedFee ? `Now: ${deliveryFacts(toDeliverySettings(savedFee)).join(' · ')}` : 'Not set: each vendor decides. A shop that never set a fee delivers for free.'}</Muted>
        {feeFor !== '' ? <DeliveryForm draft={fee} currency={feeFor} onChange={setFee} /> : null}
        {problem?.where === 'all' ? <Notice kind="error">{problem.text}</Notice> : null}
        <Row><Button label="Save for all vendors" disabled={feeAction.busy || feeFor === ''} onClick={() => { void saveFeeForAll(); }} /></Row>
      </Card>
      <Card title="One vendor">
        <Muted>Change a shop yourself, also when vendors may not. Past orders keep their currency.</Muted>
        {shops.error ? <Notice kind="error">{shops.error}</Notice> : null}
        {shopAction.message ? <Notice kind={shopAction.message.kind}>{shopAction.message.text}</Notice> : null}
        <Row>
          <Select label="Vendor" value={shopId} onChange={(id) => { void openShop(id); }}
            options={[{ value: '', label: 'Choose' }, ...(shops.data ?? []).map((s) => ({ value: s.id, label: `${s.shop_name.trim() === '' ? s.id.slice(0, 8) : s.shop_name} · ${s.currency}` }))]} />
          {shop ? <Select label="Shop currency" value={shopCurrency} onChange={setShopCurrency} options={choices} /> : null}
          {shop ? <Button label="Change currency" disabled={shopAction.busy || shopCurrency === shop.currency} onClick={() => { void change(); }} /> : null}
        </Row>
        {shop ? <DeliveryForm draft={shopFee} currency={shop.currency} onChange={setShopFee} /> : null}
        {problem?.where === 'shop' ? <Notice kind="error">{problem.text}</Notice> : null}
        {shop ? <Row><Button label="Save delivery fee" disabled={shopAction.busy} onClick={() => { void saveShopFee(); }} /></Row> : null}
      </Card>
    </Shell>
  );
}
''')

p.create('apps/web/src/components/CountryCurrencies.tsx', ''''use client';
import { useEffect, useState } from 'react';
import { currencyName } from '@lelelolo/types';
import { Button, Card, Muted, Notice, Row, Select, Switch } from './ui';
import { CURRENCIES } from '../lib/browserLists';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';

type CountryRef = { id: string; name_en: string; currency: string };

/** Currencies offered: which currencies the franchises and vendors of a Country may use. The Country's own currency is always offered. */
export const CountryCurrencies = ({ countries, version }: { countries: readonly CountryRef[]; version: string }) => {
  const client = getClient();
  const [countryId, setCountryId] = useState('');
  const [chosen, setChosen] = useState<readonly string[]>([]);
  const [listed, setListed] = useState<readonly string[]>([]);
  const offered = useLoad<{ currency: string }[]>(async () => (client && countryId !== '' ? client.from('country_currencies').select('currency').eq('country_id', countryId).order('position') : { data: [], error: null }), true, `${countryId}|${version}`);
  const { busy, message, run } = useAction();
  const country = countries.find((c) => c.id === countryId) ?? null;
  useEffect(() => { const codes = (offered.data ?? []).map((o) => o.currency); setChosen(codes); setListed(codes); }, [offered.data]);

  const add = (code: string) => { if (code === '') return; setListed((l) => (l.includes(code) ? l : [...l, code])); setChosen((c) => (c.includes(code) ? c : [...c, code])); };
  const toggle = (code: string, on: boolean) => setChosen((cur) => (on ? [...cur, code] : cur.filter((c) => c !== code)));
  const codes = listed.filter((c) => chosen.includes(c) || c === country?.currency);
  const save = () => {
    if (!client || !country) return;
    void run(async () => client.rpc('set_country_currencies', { p_country: country.id, p_codes: codes }), 'Currencies saved.', offered.reload);
  };

  return (
    <Card title="Currencies offered">
      <Muted>Choose a country, then add the currencies its franchises and vendors may use. A currency a shop still uses cannot be taken away.</Muted>
      {offered.error ? <Notice kind="error">{offered.error}</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <Select label="Country" value={countryId} onChange={setCountryId} options={[{ value: '', label: 'Choose' }, ...countries.map((c) => ({ value: c.id, label: c.name_en }))]} />
      {country ? (
        <>
          {listed.map((c) => <Switch key={c} label={`${currencyName(c)}${c === country.currency ? ' · default currency' : ''}`} value={chosen.includes(c) || c === country.currency} onChange={(v) => toggle(c, v)} disabled={c === country.currency} />)}
          <Row>
            <Select label="Add a currency" value="" onChange={add} options={[{ value: '', label: 'Choose' }, ...CURRENCIES.filter((c) => !listed.includes(c)).map((c) => ({ value: c, label: currencyName(c) }))]} />
            <Button label={busy ? 'Saving…' : 'Save currencies'} onClick={save} disabled={busy || codes.length === 0} />
          </Row>
        </>
      ) : null}
    </Card>
  );
};
''')

p.create('apps/web/src/components/DeliveryForm.tsx', ''''use client';
import { deliveryModes, type DeliveryDraft } from '@lelelolo/types';
import { Field, Muted, Row, Select } from './ui';

const MODE = { fixed: 'Fixed fee', distance: 'By distance' } as const;

/** The boxes of a Delivery fee (Vendor rules): the same ones as in the vendor app. Empty boxes mean none. */
export const DeliveryForm = ({ draft, currency, onChange }: { draft: DeliveryDraft; currency: string; onChange: (d: DeliveryDraft) => void }) => {
  const money = (label: string, key: 'fee' | 'perKm' | 'freeOver' | 'minOrder') => (
    <Field kind="money" currency={currency} label={`${label} (${currency})`} value={draft[key]} onChange={(v) => onChange({ ...draft, [key]: v })} inputMode="decimal" maxLength={12} />
  );
  return (
    <>
      <Row>
        <Select label="Delivery fee" value={draft.mode} onChange={(v) => onChange({ ...draft, mode: v === 'distance' ? 'distance' : 'fixed' })} options={deliveryModes.map((m) => ({ value: m, label: MODE[m] }))} />
        {money(draft.mode === 'fixed' ? 'Fixed fee' : 'Starting price', 'fee')}
        {draft.mode === 'distance' ? money('Price per km', 'perKm') : null}
        {money('Free delivery over', 'freeOver')}
        <Field label="Delivery distance limit (km)" value={draft.limitKm} onChange={(v) => onChange({ ...draft, limitKm: v.replace(/[^0-9.]/g, '') })} inputMode="decimal" maxLength={5} />
        {money('Minimum order', 'minOrder')}
      </Row>
      {draft.mode === 'distance' ? <Muted>Measured in a straight line from the shop. A km that is started counts as a whole km. A shop without a location is skipped.</Muted> : null}
    </>
  );
};
''')

p.create('apps/web/src/components/ExchangeRates.tsx', '\'use client\';\nimport { useState } from \'react\';\nimport { currencyName } from \'@lelelolo/types\';\nimport { Button, Card, Field, Muted, Notice, Row, Select, Table } from \'./ui\';\nimport { CURRENCIES } from \'../lib/browserLists\';\nimport { getClient } from \'../lib/supabase\';\nimport { useAction, useLoad } from \'../lib/useLoad\';\n\ntype Rate = { currency: string; per_usd: number | string; updated_at: string };\n/** Up to six decimals, above zero (the database checks the same range). */\nconst rateOk = (text: string): boolean => /^\\d+(\\.\\d{1,6})?$/.test(text.trim()) && Number(text) > 0 && Number(text) <= 10_000_000;\n\n/** Exchange rate: how much of a currency one US dollar is worth. Used to compare shops only, never to charge. */\nexport const ExchangeRates = () => {\n  const client = getClient();\n  const rates = useLoad<Rate[]>(async () => (client ? client.from(\'exchange_rates\').select(\'currency, per_usd, updated_at\').order(\'currency\') : { data: null, error: { message: \'not connected\' } }));\n  const [currency, setCurrency] = useState(\'\');\n  const [rate, setRate] = useState(\'\');\n  const { busy, message, run } = useAction();\n  const save = async (code: string, value: number | null) => {\n    if (!client) return;\n    const ok = await run(async () => client.rpc(\'set_exchange_rate\', { p_currency: code, p_per_usd: value }), value === null ? \'Exchange rate removed.\' : \'Exchange rate saved.\', rates.reload);\n    if (ok) { setCurrency(\'\'); setRate(\'\'); }\n  };\n  return (\n    <Card title="Exchange rate">\n      <Muted>How much one US dollar is worth in each currency. It only compares shops (Lowest price, the price filter and the &quot;about&quot; amount). Customers always pay in the shop&apos;s own currency. Update it yourself when rates move.</Muted>\n      {rates.error ? <Notice kind="error">{rates.error}</Notice> : null}\n      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}\n      <Table head={[\'Currency\', \'1 US dollar =\', \'Last change\', \'\']} empty="No exchange rates yet." loading={rates.loading}\n        rows={(rates.data ?? []).map((r) => [currencyName(r.currency), `${Number(r.per_usd)} ${r.currency}`, new Date(r.updated_at).toLocaleString(),\n          r.currency === \'USD\' ? \'\' : <Button key={r.currency} label="Remove" variant="secondary" disabled={busy} onClick={() => { void save(r.currency, null); }} />])} />\n      <Row>\n        <Select label="Currency" value={currency} onChange={setCurrency} options={[{ value: \'\', label: \'Choose\' }, ...CURRENCIES.filter((c) => c !== \'USD\').map((c) => ({ value: c, label: currencyName(c) }))]} />\n        <Field label={`1 US dollar = how much${currency ? ` ${currency}` : \'\'}`} value={rate} onChange={setRate} inputMode="decimal" maxLength={14} />\n        <Button label="Save exchange rate" disabled={busy || currency === \'\' || !rateOk(rate)} onClick={() => { void save(currency, Number(rate)); }} />\n      </Row>\n    </Card>\n  );\n};\n')

p.create('apps/web/src/lib/browserLists.ts', '''/** The browser's own lists of time zones and currencies; older browsers without them get a short list. */
export const browserList = (kind: 'timeZone' | 'currency', fallback: string[]): string[] => {
  const fn = (Intl as unknown as { supportedValuesOf?: (k: string) => string[] }).supportedValuesOf;
  return fn ? fn(kind) : fallback;
};
export const CURRENCIES = browserList('currency', ['THB', 'USD', 'EUR', 'JPY', 'VND', 'IDR', 'MYR', 'SGD', 'PHP', 'CNY', 'INR', 'GBP', 'AUD']);
''')

p.create('packages/db-tests/src/deliveryOptions.test.ts', '''import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const q = (v: unknown) => `'${JSON.stringify(v).replace(/'/g, "''")}'::jsonb`;
const su = async <T = Record<string, unknown>>(sql: string): Promise<T[]> => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); return (await db.query<T>(sql)).rows; };
const product = (x: Record<string, unknown> = {}) => ({ type: 'product', title: 'Rice', priceMinor: 10000, serviceLocation: 'vendor_delivers', paymentMethods: ['cash'], active: true, ...x });
const save = async (o: unknown) => (await as<{ id: string }>(db, ID.vendorA, `select public.save_offer(${q(o)}) as id`))[0]!.id;
const fee = (x: Record<string, unknown> = {}) => ({ currency: 'THB', mode: 'fixed', feeMinor: 4000, ...x });
const setFee = (d: unknown, who: string = ID.vendorA, vendor = 'null') => errorOf(db, who, `select public.set_shop_delivery(${q(d)}, ${vendor})`);
const orderSql = (items: unknown, way = 'delivery', shown: number | null = null, at = '13.7663, 100.5018', coupon: string | null = null) =>
  `select public.place_order('${ID.vendorA}', ${q(items)}, null, 'cash', ${at}, '${way}', ${coupon ? `'${coupon}'` : 'null'}, ${shown ?? 'null'}) as id`;
const order = async (...a: Parameters<typeof orderSql>) => (await su(`select 1`), (await as<{ id: string }>(db, ID.custA, orderSql(...a)))[0]!.id);
const row = async (id: string) => (await su<{ locked_price_minor: number; delivery_fee_minor: number; discount_minor: number; currency: string }>(`select locked_price_minor, delivery_fee_minor, discount_minor, currency from orders where id = '${id}'`))[0]!;
const quote = async (total: number, at = 'null, null') => (await as<{ r: Record<string, unknown> }>(db, 'anon', `select public.delivery_quote('${ID.vendorA}', ${total}, ${at}) as r`))[0]!.r;
const NEAR = '13.7663, 100.5018'; // about 1.1 km north of the shop
const FAR = '13.8463, 100.5018'; // about 10 km
beforeEach(async () => { db = await makeDb(); await su(`update vendors set lat = 13.7563, lng = 100.5018, address = '1 Road' where id = '${ID.vendorA}'`); });

describe('Fixed fee', () => {
  it('is added to a delivery order, kept on its own, and never to a pickup', async () => {
    const id = await save(product());
    expect(await setFee(fee())).toBeNull();
    const items = [{ offer_id: id, quantity: 2 }];
    expect(await row(await order(items, 'delivery', 4000, 'null, null'))).toEqual({ locked_price_minor: 24000, delivery_fee_minor: 4000, discount_minor: 0, currency: 'THB' });
    expect(await row(await order(items, 'pickup'))).toMatchObject({ locked_price_minor: 20000, delivery_fee_minor: 0 });
    expect(await row(await order(items, 'at_my_place'))).toMatchObject({ locked_price_minor: 20000, delivery_fee_minor: 0 });
  });
  it('an order with a fee the customer did not see is refused, and it cannot be changed later', async () => {
    const items = [{ offer_id: await save(product()), quantity: 1 }];
    await setFee(fee());
    expect(await errorOf(db, ID.custA, orderSql(items))).toContain('delivery fee changed');
    expect(await errorOf(db, ID.custA, orderSql(items, 'delivery', 100))).toContain('delivery fee changed');
    expect(await errorOf(db, ID.custA, orderSql(items, 'pickup', 4000))).toContain('delivery fee changed');
    const id = await order(items, 'delivery', 4000);
    expect(await errorOf(db, ID.vendorA, `update orders set delivery_fee_minor = 0 where id = '${id}'`)).toContain('locked');
  });
  it('Free delivery over and Minimum order look at the items before the coupon, and the coupon never lowers the fee', async () => {
    const id = await save(product());
    await setFee(fee({ freeOverMinor: 30000, minOrderMinor: 15000 }));
    await su(`insert into vendor_coupons (franchise_id, vendor_id, code, percent_off) values ('${ID.fA}', '${ID.vendorA}', 'HALF', 50)`);
    expect(await quote(10000)).toMatchObject({ status: 'below_minimum', min_order_minor: 15000 });
    expect(await errorOf(db, ID.custA, orderSql([{ offer_id: id, quantity: 1 }], 'delivery', 4000))).toContain('minimum order');
    expect(await row(await order([{ offer_id: id, quantity: 1 }], 'pickup'))).toMatchObject({ locked_price_minor: 10000 });
    expect(await row(await order([{ offer_id: id, quantity: 2 }], 'delivery', 4000, NEAR, 'HALF'))).toMatchObject({ locked_price_minor: 14000, discount_minor: 10000, delivery_fee_minor: 4000 });
    expect(await row(await order([{ offer_id: id, quantity: 3 }], 'delivery', 0, NEAR, 'HALF'))).toMatchObject({ locked_price_minor: 15000, delivery_fee_minor: 0 });
  });
});

describe('By distance', () => {
  it('starting price plus every started km; the place must be shared; not beyond the limit', async () => {
    const items = [{ offer_id: await save(product()), quantity: 1 }];
    await setFee(fee({ mode: 'distance', feeMinor: 2000, perKmMinor: 800, limitM: 5000 }));
    expect(await quote(10000)).toMatchObject({ status: 'share_location', fee_minor: null });
    expect(await quote(10000, NEAR)).toMatchObject({ status: 'ok', fee_minor: 3600 });
    expect(await quote(10000, FAR)).toMatchObject({ status: 'too_far' });
    expect(await errorOf(db, ID.custA, orderSql(items, 'delivery', 0, 'null, null'))).toContain('share your location');
    expect(await errorOf(db, ID.custA, orderSql(items, 'delivery', 10000, FAR))).toContain('outside the delivery distance');
    expect(await row(await order(items, 'delivery', 3600))).toMatchObject({ locked_price_minor: 13600, delivery_fee_minor: 3600 });
  });
  it('needs the shop location', async () => {
    await su(`update vendors set lat = null, lng = null where id = '${ID.vendorA}'`);
    expect(await setFee(fee({ mode: 'distance' }))).toContain('shop location');
  });
});

describe('who sets the delivery fee', () => {
  it('the vendor, unless the franchise switched it off; the franchise and the Master always can', async () => {
    await as(db, ID.staffA, `select public.set_vendors_may_change_delivery('${ID.fA}', false)`);
    expect(await setFee(fee())).toContain('your franchise sets this');
    expect(await setFee(fee({ feeMinor: 5000 }), ID.staffA, `'${ID.vendorA}'`)).toBeNull();
    expect(await setFee(fee({ feeMinor: 6000 }), ID.master, `'${ID.vendorA}'`)).toBeNull();
    expect((await as<{ r: { may_change: boolean; delivery: { fee_minor: number } } }>(db, ID.vendorA, 'select public.my_shop_delivery() as r'))[0]!.r).toMatchObject({ may_change: false, delivery: { fee_minor: 6000 } });
    expect(await su(`select level, before->>'fee_minor' as before, after->>'fee_minor' as after from shop_changes order by created_at`)).toEqual([{ level: 'franchise', before: null, after: '5000' }, { level: 'master', before: '5000', after: '6000' }]);
    expect(await as(db, ID.vendorA, `select title from notifications where title = 'Your delivery fee was changed'`)).toHaveLength(2);
  });
  it('one fee for all shops of the franchise, new shops included, other franchises not', async () => {
    const n = (await as<{ n: number }>(db, ID.staffA, `select public.set_franchise_delivery('${ID.fA}', ${q(fee({ feeMinor: 2500, minOrderMinor: 9000 }))}) as n`))[0]!.n;
    expect(n).toBe(2);
    expect((await su(`select vendor_id from shop_delivery where fee_minor = 2500`)).length).toBe(2);
    expect(await errorOf(db, ID.staffA, `select public.set_franchise_delivery('${ID.fB}', ${q(fee())})`)).toContain('not allowed');
    await su(`insert into vendors (id, franchise_id, shop_name) values ('${ID.custA2}', '${ID.fA}', 'New shop')`);
    expect(await su(`select fee_minor, min_order_minor, currency from shop_delivery where vendor_id = '${ID.custA2}'`)).toEqual([{ fee_minor: 2500, min_order_minor: 9000, currency: 'THB' }]);
  });
  it('others cannot change or read it', async () => {
    await setFee(fee());
    for (const who of [ID.custA, ID.vendorB, ID.vendorA2]) {
      expect(await setFee(fee(), who, `'${ID.vendorA}'`)).toContain('not allowed');
      expect(await as(db, who, `select * from shop_delivery`)).toEqual([]);
    }
    expect(await errorOf(db, ID.vendorA, `update shop_delivery set fee_minor = 0`)).toContain('permission denied');
    for (const bad of [fee({ mode: 'free' }), fee({ feeMinor: -5 }), fee({ limitM: 1 }), fee({ currency: 'USD' })]) expect(await setFee(bad)).not.toBeNull();
  });
  it('after a currency change there is no delivery until the fee is typed again, or the franchise fee for that currency is used', async () => {
    await setFee(fee());
    await as(db, ID.master, `select public.set_country_currencies((select id from countries where code = 'TH'), '{THB,USD,JPY}')`);
    await as(db, ID.vendorA, `select public.set_shop_currency('USD')`);
    expect(await quote(1000)).toMatchObject({ status: 'unavailable' });
    expect(await setFee(fee())).toContain('shop currency');
    expect(await setFee(fee({ currency: 'USD', feeMinor: 150 }))).toBeNull();
    expect(await quote(1000)).toMatchObject({ status: 'ok', fee_minor: 150, currency: 'USD' });
    await as(db, ID.staffA, `select public.set_franchise_delivery('${ID.fA}', ${q(fee({ currency: 'JPY', feeMinor: 300 }))})`);
    await as(db, ID.vendorA, `select public.set_shop_currency('JPY')`);
    expect(await quote(1000)).toMatchObject({ status: 'ok', fee_minor: 300, currency: 'JPY' });
  });
});

const SIZE = { title: 'Size', pick: 'one', choices: [{ title: 'Small', extraMinor: 0 }, { title: 'Large', extraMinor: 2000 }] };
const EXTRAS = { title: 'Extras', pick: 'several', choices: [{ title: 'Egg', extraMinor: 1000 }, { title: 'Cheese', extraMinor: 1500, available: false }] };
const choice = async (title: string) => (await su<{ id: string }>(`select id from offer_option_choices where title = '${title}'`))[0]!.id;

describe('Options', () => {
  it('each choice has its own extra price, worked out by the server and kept with the order', async () => {
    const id = await save(product({ options: [SIZE, EXTRAS] }));
    const [small, large, egg] = [await choice('Small'), await choice('Large'), await choice('Egg')];
    const o = await order([{ offer_id: id, quantity: 2, choices: [large, egg] }, { offer_id: id, quantity: 1, choices: [small] }], 'pickup');
    expect(await row(o)).toMatchObject({ locked_price_minor: 36000 });
    expect(await su(`select price_minor, quantity, choices from order_items where order_id = '${o}' order by quantity desc`)).toEqual([
      { price_minor: 13000, quantity: 2, choices: [{ title: 'Large', extra_minor: 2000 }, { title: 'Egg', extra_minor: 1000 }] }, { price_minor: 10000, quantity: 1, choices: [{ title: 'Small', extra_minor: 0 }] }]);
    await save(product({ id, options: [] }));
    expect((await su(`select choices from order_items where order_id = '${o}'`)).length).toBe(2);
    expect(await row(await order([{ offer_id: id, quantity: 1 }], 'pickup'))).toMatchObject({ locked_price_minor: 10000 });
  });
  it('Pick one needs exactly one; sold out, unknown, repeated and foreign choices are refused', async () => {
    const id = await save(product({ options: [SIZE, EXTRAS] }));
    const other = await save(product({ title: 'Soup', options: [{ title: 'Spice', pick: 'several', choices: [{ title: 'Hot', extraMinor: 0 }] }] }));
    const [small, large, cheese, hot] = [await choice('Small'), await choice('Large'), await choice('Cheese'), await choice('Hot')];
    const no = async (choices: string[]) => errorOf(db, ID.custA, orderSql([{ offer_id: id, quantity: 1, choices }], 'pickup'));
    expect(await no([])).toContain('pick one');
    expect(await no([small, large])).toContain('pick one');
    for (const bad of [[small, cheese], [small, small], [small, hot], [small, ID.offerA]]) expect(await no(bad)).toContain('cannot be ordered');
    expect(await errorOf(db, ID.custA, orderSql([{ offer_id: other, quantity: 1, choices: [hot] }], 'pickup'))).toBeNull();
  });
  it('refuses bad options and leaves them alone when they are not sent', async () => {
    const bad = (options: unknown) => errorOf(db, ID.vendorA, `select public.save_offer(${q(product({ options }))})`);
    expect(await bad([{ ...SIZE, title: ' ' }])).toContain('needs a name');
    expect(await bad([{ ...SIZE, choices: [] }])).toContain('1 to 30');
    expect(await bad([{ ...SIZE, pick: 'two' }])).toContain('Pick one');
    expect(await bad([{ ...SIZE, choices: [{ title: 'Small', extraMinor: -1 }] }])).toContain('invalid price');
    expect(await bad([{ ...SIZE, choices: [{ title: 'Small', available: false }] }])).toContain('available');
    const id = await save(product({ options: [SIZE] }));
    await save(product({ id, title: 'Rice bowl' }));
    expect((await su(`select 1 from offer_option_choices`)).length).toBe(2);
    expect(await errorOf(db, ID.vendorA, `delete from offer_option_groups`)).toContain('permission denied');
    expect(await as(db, 'anon', `select title from offer_option_groups`)).toEqual([{ title: 'Size' }]);
  });
  it('after a currency change the extra prices must be typed again with the price', async () => {
    const id = await save(product({ options: [SIZE] }));
    await as(db, ID.master, `select public.set_country_currencies((select id from countries where code = 'TH'), '{THB,USD}')`);
    await as(db, ID.vendorA, `select public.set_shop_currency('USD')`);
    expect(await errorOf(db, ID.vendorA, `select public.save_offer(${q(product({ id, currency: 'USD', priceMinor: 300 }))})`)).toContain('shop currency');
    expect(await errorOf(db, ID.vendorA, `select public.save_offer(${q(product({ id, currency: 'USD', priceMinor: 300, options: [SIZE] }))})`)).toBeNull();
  });
  it('the public shop page shows the delivery settings and the options that can be ordered', async () => {
    await save(product({ options: [SIZE, EXTRAS] }));
    await setFee(fee({ minOrderMinor: 100 }));
    const s = (await as<{ r: { delivery: unknown; offers: { title: string; options: { title: string; choices: unknown[] }[] }[] } }>(db, 'anon', `select public.public_shop('${ID.vendorA}') as r`))[0]!.r;
    expect(s.delivery).toEqual({ mode: 'fixed', fee_minor: 4000, per_km_minor: 0, free_over_minor: null, limit_m: null, min_order_minor: 100 });
    expect(s.offers.find((o) => o.title === 'Rice')!.options.map((g) => [g.title, g.choices.length])).toEqual([['Size', 2], ['Extras', 1]]);
  });
});
''')

p.create('packages/db-tests/src/shopCurrency.test.ts', '''import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { currencyDigits } from '../../types/src/money';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async <T = Record<string, unknown>>(sql: string): Promise<T[]> => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); return (await db.query<T>(sql)).rows; };
const offerCurrencies = async (codes: string) => as(db, ID.master, `select public.set_country_currencies((select id from countries where code = 'TH'), '{${codes}}')`);
const shop = async (id: string = ID.vendorA) => (await su<{ currency: string }>(`select currency from vendors where id = '${id}'`))[0]!.currency;
const product = '"type":"product","title":"Paint","serviceLocation":"vendor_delivers","paymentMethods":["cash"]';
const save = (extra: string, price = 900) => `select public.save_offer('{${product},"priceMinor":${price}${extra}}'::jsonb) as r`;
const items = async () => su<{ id: string; active: boolean; currency: string; price_minor: number }>(`select id, active, currency, price_minor from offers where vendor_id = '${ID.vendorA}' and removed_at is null order by title`);
beforeEach(async () => { db = await makeDb(); });

describe('who may choose the currency', () => {
  it('the Master offers currencies in a Country; the default is always one of them', async () => {
    expect(await errorOf(db, ID.staffA, `select public.set_country_currencies((select id from countries where code = 'TH'), '{THB,USD}')`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.set_country_currencies((select id from countries where code = 'TH'), '{USD}')`)).toContain('always offered');
    expect(await errorOf(db, ID.master, `select public.set_country_currencies((select id from countries where code = 'TH'), '{THB,usd}')`)).toContain('three capital letters');
    await offerCurrencies('THB,USD,JPY');
    expect(await as(db, 'anon', `select currency from country_currencies order by position`)).toEqual([{ currency: 'THB' }, { currency: 'USD' }, { currency: 'JPY' }]);
  });
  it('a vendor picks from the offered ones, unless the franchise switched that off; staff and the Master still can', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.set_shop_currency('USD')`)).toContain('not offered');
    await offerCurrencies('THB,USD,JPY');
    await as(db, ID.vendorA, `select public.set_shop_currency('USD')`);
    expect(await shop()).toBe('USD');
    await as(db, ID.staffA, `select public.set_franchise_currency('${ID.fA}', 'JPY', false)`);
    expect(await shop()).toBe('USD');
    expect(await errorOf(db, ID.vendorA, `select public.set_shop_currency('THB')`)).toContain('your franchise sets this');
    await as(db, ID.staffA, `select public.set_shop_currency('JPY', '${ID.vendorA}')`);
    expect(await shop()).toBe('JPY');
    await as(db, ID.master, `select public.set_shop_currency('THB', '${ID.vendorA}')`);
    expect(await shop()).toBe('THB');
    expect(await su(`select level, before, after from shop_changes order by created_at`)).toEqual([
      { level: 'vendor', before: 'THB', after: 'USD' }, { level: 'franchise', before: 'USD', after: 'JPY' }, { level: 'master', before: 'JPY', after: 'THB' }]);
    expect(await as(db, ID.vendorA, `select title from notifications where title = 'Your shop currency was changed'`)).toHaveLength(2);
  });
  it('nobody else can change it, not even by writing to the tables', async () => {
    await offerCurrencies('THB,USD');
    for (const who of [ID.custA, ID.vendorB, ID.vendorA2]) expect(await errorOf(db, who, `select public.set_shop_currency('USD', '${ID.vendorA}')`)).toContain('not allowed');
    expect(await errorOf(db, 'anon', `select public.set_shop_currency('USD', '${ID.vendorA}')`)).toContain('permission denied');
    expect(await errorOf(db, ID.vendorA, `update vendors set currency = 'USD' where id = '${ID.vendorA}'`)).toContain('permission denied');
    expect(await errorOf(db, ID.vendorA, `select public.set_franchise_currency('${ID.fA}', 'USD', true)`)).toContain('not allowed');
    expect(await errorOf(db, ID.vendorA, `insert into exchange_rates (currency, per_usd) values ('THB', 1)`)).toContain('permission denied');
    expect(await errorOf(db, ID.staffA, `select public.set_exchange_rate('THB', 35)`)).toContain('only the master');
  });
  it('a currency that is in use cannot be taken away', async () => {
    await offerCurrencies('THB,USD,JPY');
    await as(db, ID.vendorA, `select public.set_shop_currency('USD')`);
    expect(await errorOf(db, ID.master, `select public.set_country_currencies((select id from countries where code = 'TH'), '{THB,JPY}')`)).toContain('shops still use USD');
    await as(db, ID.staffA, `select public.set_franchise_currency('${ID.fA}', 'JPY', true)`);
    expect(await errorOf(db, ID.master, `select public.set_country_currencies((select id from countries where code = 'TH'), '{THB,USD}')`)).toContain('still uses JPY');
  });
  it('the vendor app is told the currency, the choices and whether it may change', async () => {
    await offerCurrencies('THB,USD');
    expect((await as<{ r: unknown }>(db, ID.vendorA, `select public.my_shop_currency() as r`))[0]!.r).toEqual({ currency: 'THB', may_change: true, offered: ['THB', 'USD'] });
  });
  it('a territory moved to another Country: shops without items follow, a shop with items keeps its currency', async () => {
    await su(`delete from offers where vendor_id = '${ID.vendorB}'`);
    await as(db, ID.vendorA, save(''));
    await su(`insert into countries (code, name_en, currency, default_language, time_zone, phone_code, date_format, distance_unit) values ('JP', 'Japan', 'JPY', 'en', 'Asia/Tokyo', '+81', 'ymd', 'km')`);
    await su(`update franchises set country_id = (select id from countries where code = 'JP')`);
    expect(await shop(ID.vendorB)).toBe('JPY');
    expect(await shop(ID.vendorA)).toBe('THB');
  });
});

describe('changing the currency never converts a price', () => {
  it('items are hidden until each new price is saved, and an old price is refused', async () => {
    await offerCurrencies('THB,USD');
    await su(`delete from offers where vendor_id = '${ID.vendorA}'`);
    await as(db, ID.vendorA, save(''));
    await as(db, ID.vendorA, `select public.set_shop_currency('USD')`);
    const before = (await items())[0]!;
    expect(before).toMatchObject({ active: false, currency: 'THB', price_minor: 900 });
    expect(await errorOf(db, ID.vendorA, save(`,"id":"${before.id}"`))).toContain('price in the shop currency');
    expect(await errorOf(db, ID.vendorA, save(`,"id":"${before.id}","currency":"THB"`))).toContain('price in the shop currency');
    expect(await errorOf(db, ID.vendorA, `update offers set active = true where id = '${before.id}'`)).not.toBeNull();
    await as(db, ID.vendorA, save(`,"id":"${before.id}","currency":"USD"`, 25));
    expect((await items())[0]).toMatchObject({ active: true, currency: 'USD', price_minor: 25 });
  });
  it('going back to the old currency keeps the old prices valid', async () => {
    await offerCurrencies('THB,USD');
    await as(db, ID.vendorA, save(''));
    await as(db, ID.vendorA, `select public.set_shop_currency('USD')`);
    await as(db, ID.vendorA, `select public.set_shop_currency('THB')`);
    const x = (await items()).find((i) => i.price_minor === 900)!;
    expect(x.active).toBe(false);
    await as(db, ID.vendorA, save(`,"id":"${x.id}"`));
    expect((await items()).find((i) => i.id === x.id)!.active).toBe(true);
  });
  it('past orders keep their currency, new ones take the shop currency', async () => {
    await offerCurrencies('THB,JPY');
    await as(db, ID.vendorA, `select public.set_shop_currency('JPY')`);
    expect((await su<{ currency: string }>(`select currency from orders where id = '${ID.orderA}'`))[0]!.currency).toBe('THB');
    await as(db, ID.vendorA, save(',"currency":"JPY"'));
    const id = (await items()).find((i) => i.active)!.id;
    await as(db, ID.custA, `select public.place_order('${ID.vendorA}', '[{"offer_id":"${id}","quantity":1}]'::jsonb, null, 'cash')`);
    expect(await errorOf(db, ID.vendorA, `update orders set currency = 'USD' where id = '${ID.orderA}'`)).toContain('locked');
    expect(await su(`select currency, locked_price_minor from orders where id <> '${ID.orderA}' and vendor_id = '${ID.vendorA}'`)).toEqual([{ currency: 'JPY', locked_price_minor: 900 }]);
  });
  it('a coupon with an amount stops, a percent coupon goes on', async () => {
    await offerCurrencies('THB,USD');
    await su(`insert into vendor_coupons (franchise_id, vendor_id, code, amount_off_minor) values ('${ID.fA}', '${ID.vendorA}', 'FIFTY', 5000)`);
    await su(`insert into vendor_coupons (franchise_id, vendor_id, code, percent_off) values ('${ID.fA}', '${ID.vendorA}', 'TEN', 10)`);
    await as(db, ID.vendorA, `select public.set_shop_currency('USD')`);
    expect(await su(`select code, active, currency from vendor_coupons order by code`)).toEqual([{ code: 'FIFTY', active: false, currency: 'THB' }, { code: 'TEN', active: true, currency: 'USD' }]);
    await expect(su(`update vendor_coupons set active = true where code = 'FIFTY'`)).rejects.toThrow('another currency');
  });
});

describe('exchange rates only compare', () => {
  it('converts with the decimals of each currency, and says nothing without a rate', async () => {
    const conv = async (n: number, a: string, b: string) => (await su<{ r: string | null }>(`select app.convert_minor(${n}, '${a}', '${b}')::text as r`))[0]!.r;
    expect(await conv(100, 'THB', 'THB')).toBe('100');
    expect(await conv(100, 'THB', 'USD')).toBeNull();
    await as(db, ID.master, `select public.set_exchange_rate('THB', 32)`);
    await as(db, ID.master, `select public.set_exchange_rate('JPY', 160)`);
    expect(await conv(3200, 'THB', 'USD')).toBe('100');
    expect(await conv(3200, 'THB', 'JPY')).toBe('160');
    expect(await conv(160, 'JPY', 'THB')).toBe('3200');
    await as(db, ID.master, `select public.set_exchange_rate('JPY', null)`);
    expect(await conv(3200, 'THB', 'JPY')).toBeNull();
    expect(await errorOf(db, ID.master, `select public.set_exchange_rate('THB', 0)`)).toContain('above zero');
    expect(await errorOf(db, ID.master, `select public.set_exchange_rate('USD', 2)`)).toContain('base');
  });
  it('knows the same decimals as the apps', async () => {
    const codes = Intl.supportedValuesOf('currency');
    const rows = await su<{ c: string; d: number }>(`select c, app.currency_digits(c) as d from unnest('{${codes.join(',')}}'::text[]) c`);
    for (const r of rows) expect(r.d, r.c).toBe(currencyDigits(r.c));
  });
});

describe('totals per currency are never added together', () => {
  it('earnings, customers and the franchise numbers list each currency', async () => {
    await offerCurrencies('THB,USD');
    await su(`alter table orders disable trigger user`);
    await su(`update orders set status = 'done' where id = '${ID.orderA}'`);
    await su(`insert into orders (franchise_id, customer_id, vendor_id, status, locked_price_minor, payment_method, currency) values ('${ID.fA}', '${ID.custA}', '${ID.vendorA}', 'done', 700, 'cash', 'USD'), ('${ID.fA}', '${ID.custA}', '${ID.vendorA}', 'done', 300, 'cash', 'USD')`);
    await su(`alter table orders enable trigger user`);
    const thb = (await su<{ a: number }>(`select locked_price_minor + approved_extras_minor as a from orders where id = '${ID.orderA}'`))[0]!.a;
    const both = [{ currency: 'USD', amount_minor: 1000 }, { currency: 'THB', amount_minor: thb }];
    const e = (await as<{ r: { currency: string; today: unknown; total: { jobs: number; amounts: unknown } } }>(db, ID.vendorA, `select public.my_earnings() as r`))[0]!.r;
    expect(e.currency).toBe('THB');
    expect(e.total).toEqual({ jobs: 3, amounts: both });
    expect((await as<{ r: Array<{ spent: unknown }> }>(db, ID.vendorA, `select public.my_customers() as r`))[0]!.r[0]!.spent).toEqual(both);
    expect((await as<{ gross_done_30d: unknown }>(db, ID.staffA, `select gross_done_30d from public.franchise_stats('${ID.fA}')`))[0]!.gross_done_30d).toEqual(both);
  });
  it('no finished orders gives an empty list', async () => {
    const e = (await as<{ r: { total: unknown } }>(db, ID.vendorB, `select public.my_earnings() as r`))[0]!.r;
    expect(e.total).toEqual({ jobs: 0, amounts: [] });
  });
});
''')

p.create('packages/discovery/src/currencies.test.ts', '''import { describe, expect, it } from 'vitest';
import { listingsFromRows } from './rows';
import { searchVendors, type SearchFilters } from './search';

const id = (n: number) => `00000000-0000-4000-8000-00000000000${n}`;
const vendor = (n: number) => ({ id: id(n), shop_name: `Shop ${n}`, category_id: id(9), lat: 13.75, lng: 100.5, online: true, published: true, approved: true, schedule: [] });
const offers = [{ vendor_id: id(1), price_minor: 30000, currency: 'THB' }, { vendor_id: id(2), price_minor: 500, currency: 'USD' }, { vendor_id: id(3), price_minor: 100, currency: 'EUR' }];
const list = listingsFromRows([vendor(1), vendor(2), vendor(3)], offers, [], undefined, [], { currency: 'THB', rates: new Map([['USD', 1], ['THB', 32]]) });
const filters = (x: Partial<SearchFilters>): SearchFilters => ({ center: { lat: 13.75, lng: 100.5 }, radiusM: 5000, categoryIds: [], availableNow: false, verifiedOnly: false, sort: 'lowest_price', now: { weekday: 1, minutes: 600 }, ...x });

describe('shops with different currencies', () => {
  it('keep their own price and are compared in the currency of the customer', () => {
    expect(list.map((v) => [v.minPriceMinor, v.currency, v.comparePriceMinor])).toEqual([[30000, 'THB', 30000], [500, 'USD', 16000], [100, 'EUR', null]]);
    expect(searchVendors(list, filters({})).map((v) => v.id)).toEqual([id(2), id(1), id(3)]); // no rate: last
  });
  it('the price filter uses the compared price, and leaves out a shop whose price cannot be compared', () => {
    expect(searchVendors(list, filters({ priceMaxMinor: 20000 })).map((v) => v.id)).toEqual([id(2)]);
  });
});
''')

p.create('packages/supabase/src/delivery.ts', '''import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { deliveryPayload, DeliveryQuoteSchema, DeliveryRowSchema, toDeliveryQuote, toDeliverySettings, type DeliveryQuote, type DeliverySettings, type GeoPoint } from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

/** settings null = never set (delivery is free). mayChange false = the franchise sets it. */
export type MyDelivery = { currency: string; mayChange: boolean; hasLocation: boolean; settings: DeliverySettings | null };
const MyDeliveryRow = z.object({ currency: z.string().length(3), may_change: z.boolean(), has_location: z.boolean(), delivery: DeliveryRowSchema.nullable() });

/** Delivery fee and Minimum order (migration 0112). The database decides who may change them and works out every fee. */
export const createDeliveryApi = (client: SupabaseClient) => ({
  /** The signed-in vendor's own settings, or null when this account has no shop yet. */
  async mine(): Promise<ApiResult<MyDelivery | null>> {
    const { data, error } = await client.rpc('my_shop_delivery');
    if (error) return failed(error);
    if (data === null) return ok(null);
    const row = MyDeliveryRow.safeParse(data);
    return row.success ? ok({ currency: row.data.currency, mayChange: row.data.may_change, hasLocation: row.data.has_location, settings: row.data.delivery === null ? null : toDeliverySettings(row.data.delivery) }) : unexpected();
  },
  async save(settings: DeliverySettings): Promise<ApiResult<null>> {
    const { error } = await client.rpc('set_shop_delivery', { p_delivery: deliveryPayload(settings) });
    return error ? failed(error) : ok(null);
  },
  /** The fee for one order. `totalMinor` is the items before any coupon. */
  async quote(vendorId: string, totalMinor: number, location: GeoPoint | null): Promise<ApiResult<DeliveryQuote>> {
    const { data, error } = await client.rpc('delivery_quote', { p_vendor: vendorId, p_total: totalMinor, p_lat: location?.lat ?? null, p_lng: location?.lng ?? null });
    if (error) return failed(error);
    const row = DeliveryQuoteSchema.safeParse(data);
    return row.success ? ok(toDeliveryQuote(row.data)) : unexpected();
  },
});
export type DeliveryApi = ReturnType<typeof createDeliveryApi>;
''')

p.create('packages/types/src/delivery.ts', '''import { translate, type TranslationKey } from '@lelelolo/i18n';
import { z } from 'zod';
import { formatMoney, minorToPlain, parseMoney } from './money';

// Delivery fee and Minimum order (migration 0112). The server works out every fee; this only reads, checks and shows.
export const deliveryModes = ['fixed', 'distance'] as const;
export type DeliveryMode = (typeof deliveryModes)[number];

/** feeMinor is the Fixed fee, or the starting price of By distance. Amounts are in `currency`. */
export type DeliverySettings = { currency: string; mode: DeliveryMode; feeMinor: number; perKmMinor: number; freeOverMinor: number | null; limitM: number | null; minOrderMinor: number };
export const DeliveryRowSchema = z.object({
  currency: z.string().length(3), mode: z.enum(deliveryModes), fee_minor: z.number().int(), per_km_minor: z.number().int(),
  free_over_minor: z.number().int().nullable(), limit_m: z.number().int().nullable(), min_order_minor: z.number().int(),
});
export const toDeliverySettings = (r: z.infer<typeof DeliveryRowSchema>): DeliverySettings => ({
  currency: r.currency, mode: r.mode, feeMinor: r.fee_minor, perKmMinor: r.per_km_minor, freeOverMinor: r.free_over_minor, limitM: r.limit_m, minOrderMinor: r.min_order_minor,
});

/** The form, as typed. An empty box means "none" (or a fee of zero). */
export type DeliveryDraft = { mode: DeliveryMode; fee: string; perKm: string; freeOver: string; limitKm: string; minOrder: string };
export const emptyDeliveryDraft: DeliveryDraft = { mode: 'fixed', fee: '', perKm: '', freeOver: '', limitKm: '', minOrder: '' };
export const LIMIT_KM_MAX = 200;
/** Settings typed in another currency are never offered as the new amounts: only the kind of fee and the distance stay. */
export const toDeliveryDraft = (s: DeliverySettings | null, currency: string): DeliveryDraft => {
  if (s === null) return emptyDeliveryDraft;
  const same = s.currency === currency;
  const amount = (minor: number | null): string => (!same || minor === null || minor === 0 ? '' : minorToPlain(minor, currency));
  return { mode: s.mode, fee: amount(s.feeMinor), perKm: amount(s.perKmMinor), freeOver: amount(s.freeOverMinor), limitKm: s.limitM === null ? '' : String(s.limitM / 1000), minOrder: amount(s.minOrderMinor) };
};
export const readDeliveryDraft = (d: DeliveryDraft, currency: string): { ok: true; settings: DeliverySettings } | { ok: false; problem: TranslationKey } => {
  const read = (text: string): number | null => (text.trim() === '' ? 0 : parseMoney(text, currency));
  const [fee, perKm, freeOver, minOrder] = [read(d.fee), d.mode === 'distance' ? read(d.perKm) : 0, read(d.freeOver), read(d.minOrder)];
  if (fee === null || perKm === null || freeOver === null || minOrder === null) return { ok: false, problem: 'field.err.money' };
  const km = d.limitKm.trim() === '' ? null : Number(d.limitKm);
  if (km !== null && !(km >= 0.1 && km <= LIMIT_KM_MAX)) return { ok: false, problem: 'dlv.err.limit' };
  return { ok: true, settings: { currency, mode: d.mode, feeMinor: fee, perKmMinor: perKm, freeOverMinor: freeOver === 0 ? null : freeOver, limitM: km === null ? null : Math.round(km * 1000), minOrderMinor: minOrder } };
};
/** What set_shop_delivery and set_franchise_delivery expect. */
export const deliveryPayload = (s: DeliverySettings) => ({ currency: s.currency, mode: s.mode, feeMinor: s.feeMinor, perKmMinor: s.perKmMinor, freeOverMinor: s.freeOverMinor, limitM: s.limitM, minOrderMinor: s.minOrderMinor });

/** The parts of a shop's delivery in plain words, for the shop page: the fee, then what else applies. */
export const deliveryFacts = (s: DeliverySettings): string[] => {
  const money = (minor: number): string => formatMoney(minor, s.currency);
  const fee = s.mode === 'distance' ? translate('dlv.fact.distance', { start: money(s.feeMinor), km: money(s.perKmMinor) }) : s.feeMinor === 0 ? translate('dlv.fact.free') : translate('dlv.fact.fixed', { amount: money(s.feeMinor) });
  return [fee, ...(s.freeOverMinor !== null ? [translate('dlv.fact.freeOver', { amount: money(s.freeOverMinor) })] : []),
    ...(s.limitM !== null ? [translate('dlv.fact.limit', { km: s.limitM / 1000 })] : []), ...(s.minOrderMinor > 0 ? [translate('dlv.fact.min', { amount: money(s.minOrderMinor) })] : [])];
};

/** The server's answer for one order. feeMinor is null while the place is unknown. */
export const DeliveryQuoteSchema = z.object({
  status: z.enum(['ok', 'share_location', 'too_far', 'below_minimum', 'unavailable']), currency: z.string().length(3),
  fee_minor: z.number().int().nullable().optional(), min_order_minor: z.number().int().optional(), limit_m: z.number().int().nullable().optional(),
});
export type DeliveryQuote = { status: z.infer<typeof DeliveryQuoteSchema>['status']; currency: string; feeMinor: number | null; minOrderMinor: number; limitM: number | null };
export const toDeliveryQuote = (r: z.infer<typeof DeliveryQuoteSchema>): DeliveryQuote => ({ status: r.status, currency: r.currency, feeMinor: r.fee_minor ?? null, minOrderMinor: r.min_order_minor ?? 0, limitM: r.limit_m ?? null });
/** Why delivery cannot be ordered right now, or null when it can. */
export const deliveryProblem = (q: DeliveryQuote): string | null => {
  switch (q.status) {
    case 'ok': return null;
    case 'share_location': return translate('err.dlvLocation');
    case 'too_far': return translate('err.dlvTooFar');
    case 'below_minimum': return translate('dlv.belowMin', { amount: formatMoney(q.minOrderMinor, q.currency) });
    case 'unavailable': return translate('err.dlvUnavailable');
  }
};
''')

p.create('packages/types/src/deliveryOptions.test.ts', '''import { describe, expect, it } from 'vitest';
import { deliveryFacts, deliveryProblem, readDeliveryDraft, toDeliveryDraft, type DeliverySettings } from './delivery';
import { cartKey, choicesComplete, choiceTitles, extrasMinor, pickChoice, quantityOf, readGroupDrafts, toGroupDrafts, toOptionGroups, withQuantity } from './options';

const S: DeliverySettings = { currency: 'THB', mode: 'distance', feeMinor: 2000, perKmMinor: 850, freeOverMinor: 50000, limitM: 7500, minOrderMinor: 10000 };
describe('delivery fee form', () => {
  it('reads back what was saved', () => {
    const d = toDeliveryDraft(S, 'THB');
    expect(d).toEqual({ mode: 'distance', fee: '20.00', perKm: '8.50', freeOver: '500.00', limitKm: '7.5', minOrder: '100.00' });
    expect(readDeliveryDraft(d, 'THB')).toEqual({ ok: true, settings: S });
  });
  it('amounts typed in another currency are never offered as the new ones', () => {
    expect(toDeliveryDraft(S, 'USD')).toEqual({ mode: 'distance', fee: '', perKm: '', freeOver: '', limitKm: '7.5', minOrder: '' });
  });
  it('uses the decimals of the currency and refuses bad input', () => {
    const d = { mode: 'fixed' as const, fee: '300', perKm: 'x', freeOver: '', limitKm: '', minOrder: '' };
    expect(readDeliveryDraft(d, 'JPY')).toEqual({ ok: true, settings: { currency: 'JPY', mode: 'fixed', feeMinor: 300, perKmMinor: 0, freeOverMinor: null, limitM: null, minOrderMinor: 0 } });
    expect(readDeliveryDraft({ ...d, fee: '3.5' }, 'JPY')).toEqual({ ok: false, problem: 'field.err.money' });
    expect(readDeliveryDraft({ ...d, limitKm: '900' }, 'JPY')).toEqual({ ok: false, problem: 'dlv.err.limit' });
  });
  it('is described in plain words', () => {
    expect(deliveryFacts(S)).toEqual(['Delivery fee ฿20 + ฿8.50 per km', 'Free delivery over ฿500', 'Delivers up to 7.5 km', 'Minimum order ฿100']);
    expect(deliveryFacts({ ...S, mode: 'fixed', feeMinor: 0, freeOverMinor: null, limitM: null, minOrderMinor: 0 })).toEqual(['Free delivery']);
    expect(deliveryProblem({ status: 'below_minimum', currency: 'JPY', feeMinor: 300, minOrderMinor: 2000, limitM: null })).toBe('The minimum order for delivery is ¥2,000.');
    expect(deliveryProblem({ status: 'ok', currency: 'JPY', feeMinor: 300, minOrderMinor: 0, limitM: null })).toBeNull();
  });
});

const id = (n: number) => `00000000-0000-4000-8000-00000000000${n}`;
const groups = toOptionGroups([
  { id: id(2), title: 'Extras', pick: 'several', sort: 1, offer_option_choices: [{ id: id(5), title: 'Egg', extra_minor: 1000, available: true, sort: 0 }] },
  { id: id(1), title: 'Size', pick: 'one', sort: 0, offer_option_choices: [{ id: id(4), title: 'Large', extra_minor: 2000, available: true, sort: 1 }, { id: id(3), title: 'Small', extra_minor: 0, available: true, sort: 0 }] },
]);
describe('options', () => {
  it('pick one replaces, pick several adds and removes', () => {
    const [size, extras] = groups;
    let p = pickChoice(size!, id(3), []);
    expect(choicesComplete(groups, [])).toBe(false);
    p = pickChoice(size!, id(4), p);
    p = pickChoice(extras!, id(5), p);
    expect(p).toEqual([id(4), id(5)]);
    expect(choicesComplete(groups, p)).toBe(true);
    expect(extrasMinor(groups, p)).toBe(3000);
    expect(choiceTitles(groups, p)).toBe('Large, Egg');
    expect(pickChoice(extras!, id(5), p)).toEqual([id(4)]);
  });
  it('the same item with other choices is another line of the cart', () => {
    let cart = withQuantity([], id(9), [id(4), id(5)], 1);
    cart = withQuantity(cart, id(9), [id(3)], 2);
    expect(quantityOf(cart, id(9), [id(5), id(4)])).toBe(1);
    expect(cart).toHaveLength(2);
    expect(withQuantity(cart, id(9), [id(3)], 0)).toHaveLength(1);
    expect(withQuantity([], id(9), [], 500)[0]!.quantity).toBe(99);
    expect(cartKey(id(9), [])).toBe(id(9));
  });
  it('the form reads back what was saved, and drops old extra prices after a currency change', () => {
    const drafts = toGroupDrafts(groups, 'THB');
    expect(drafts[0]).toEqual({ title: 'Size', pick: 'one', choices: [{ title: 'Small', extra: '', available: true }, { title: 'Large', extra: '20.00', available: true }] });
    const read = readGroupDrafts(drafts, 'THB');
    expect(read.ok && read.groups[0]!.choices[1]).toEqual({ title: 'Large', extraMinor: 2000, available: true });
    expect(toGroupDrafts(groups, 'USD', false)[0]!.choices[1]!.extra).toBe('');
  });
  it('says what is missing', () => {
    const c = { title: 'A', extra: '', available: true };
    expect(readGroupDrafts([{ title: '', pick: 'one', choices: [c] }], 'THB')).toEqual({ ok: false, problem: 'opt.err.groupName' });
    expect(readGroupDrafts([{ title: 'Size', pick: 'one', choices: [{ title: '', extra: '', available: true }] }], 'THB')).toEqual({ ok: false, problem: 'opt.err.choices' });
    expect(readGroupDrafts([{ title: 'Size', pick: 'one', choices: [{ title: '', extra: '5', available: true }] }], 'THB')).toEqual({ ok: false, problem: 'opt.err.choiceName' });
    expect(readGroupDrafts([{ title: 'Size', pick: 'one', choices: [{ ...c, available: false }] }], 'THB')).toEqual({ ok: false, problem: 'opt.err.oneAvailable' });
    expect(readGroupDrafts([{ title: 'Size', pick: 'one', choices: [{ ...c, extra: 'x' }] }], 'THB')).toEqual({ ok: false, problem: 'field.err.money' });
  });
});
''')

p.create('packages/types/src/options.ts', '''import { type TranslationKey } from '@lelelolo/i18n';
import { z } from 'zod';
import { minorToPlain, parseMoney } from './money';

// Options on an item (migration 0112): groups of choices, each choice with its own extra price in the currency of the item.
export const optionPicks = ['one', 'several'] as const;
export type OptionPick = (typeof optionPicks)[number];
export const MAX_OPTION_GROUPS = 10;
export const MAX_OPTION_CHOICES = 30;
export const OptionChoiceSchema = z.object({ id: z.string().uuid().optional(), title: z.string().trim().min(1).max(60), extraMinor: z.number().int().nonnegative(), available: z.boolean() });
export const OptionGroupSchema = z.object({ id: z.string().uuid().optional(), title: z.string().trim().min(1).max(60), pick: z.enum(optionPicks), choices: z.array(OptionChoiceSchema).min(1).max(MAX_OPTION_CHOICES) });
export type OptionGroup = z.infer<typeof OptionGroupSchema>;

/** The columns to read with an item, and the rows they come back as. */
export const OPTION_COLUMNS = 'offer_option_groups(id, title, pick, sort, offer_option_choices(id, title, extra_minor, available, sort))';
export const OptionRowsSchema = z.array(z.object({
  id: z.string().uuid(), title: z.string(), pick: z.enum(optionPicks), sort: z.number().int(),
  offer_option_choices: z.array(z.object({ id: z.string().uuid(), title: z.string(), extra_minor: z.number().int(), available: z.boolean(), sort: z.number().int() })),
}));
const bySort = (a: { sort: number }, b: { sort: number }): number => a.sort - b.sort;
export const toOptionGroups = (rows: z.infer<typeof OptionRowsSchema> | undefined): OptionGroup[] =>
  [...(rows ?? [])].sort(bySort).map((g) => ({ id: g.id, title: g.title, pick: g.pick, choices: [...g.offer_option_choices].sort(bySort).map((c) => ({ id: c.id, title: c.title, extraMinor: c.extra_minor, available: c.available })) }));
/** What save_offer expects. */
export const optionsPayload = (groups: readonly OptionGroup[]) => groups.map((g) => ({ title: g.title, pick: g.pick, choices: g.choices.map((c) => ({ title: c.title, extraMinor: c.extraMinor, available: c.available })) }));

// ----- The vendor's form, as typed -----
export type ChoiceDraft = { title: string; extra: string; available: boolean };
export type GroupDraft = { title: string; pick: OptionPick; choices: readonly ChoiceDraft[] };
export const emptyChoice: ChoiceDraft = { title: '', extra: '', available: true };
export const emptyGroup: GroupDraft = { title: '', pick: 'one', choices: [emptyChoice, emptyChoice] };
/** `keepPrices` false: the shop's currency changed, so the old extra prices are never offered as the new ones. */
export const toGroupDrafts = (groups: readonly OptionGroup[], currency: string | null, keepPrices = true): GroupDraft[] =>
  groups.map((g) => ({ title: g.title, pick: g.pick, choices: g.choices.map((c) => ({ title: c.title, extra: c.extraMinor === 0 || !keepPrices ? '' : minorToPlain(c.extraMinor, currency), available: c.available })) }));
export const readGroupDrafts = (drafts: readonly GroupDraft[], currency: string | null): { ok: true; groups: OptionGroup[] } | { ok: false; problem: TranslationKey } => {
  const groups: OptionGroup[] = [];
  for (const d of drafts) {
    if (d.title.trim() === '') return { ok: false, problem: 'opt.err.groupName' };
    const filled = d.choices.filter((c) => c.title.trim() !== '' || c.extra.trim() !== ''); // an empty line is simply not used
    if (filled.length === 0) return { ok: false, problem: 'opt.err.choices' };
    const choices: OptionGroup['choices'] = [];
    for (const c of filled) {
      if (c.title.trim() === '') return { ok: false, problem: 'opt.err.choiceName' };
      const extra = c.extra.trim() === '' ? 0 : parseMoney(c.extra, currency);
      if (extra === null) return { ok: false, problem: 'field.err.money' };
      choices.push({ title: c.title.trim(), extraMinor: extra, available: c.available });
    }
    if (d.pick === 'one' && !choices.some((c) => c.available)) return { ok: false, problem: 'opt.err.oneAvailable' };
    groups.push({ title: d.title.trim(), pick: d.pick, choices });
  }
  return { ok: true, groups };
};

// ----- The customer's cart -----
/** One line of the cart: an item with what was picked. The same item with other choices is another line. */
export type CartLine = { key: string; offerId: string; choiceIds: readonly string[]; quantity: number };
export const cartKey = (offerId: string, choiceIds: readonly string[]): string => [offerId, ...[...choiceIds].sort()].join('|');
/** Sets the quantity of one line; zero removes it. */
export const withQuantity = (cart: readonly CartLine[], offerId: string, choiceIds: readonly string[], quantity: number): CartLine[] => {
  const key = cartKey(offerId, choiceIds);
  const n = Math.max(0, Math.min(99, quantity));
  if (n === 0) return cart.filter((l) => l.key !== key);
  return cart.some((l) => l.key === key) ? cart.map((l) => (l.key === key ? { ...l, quantity: n } : l)) : [...cart, { key, offerId, choiceIds: [...choiceIds], quantity: n }];
};
export const quantityOf = (cart: readonly CartLine[], offerId: string, choiceIds: readonly string[] = []): number => cart.find((l) => l.key === cartKey(offerId, choiceIds))?.quantity ?? 0;
/** Picks a choice: "one" replaces the earlier choice of the group, "several" switches it on or off. */
export const pickChoice = (group: OptionGroup, choiceId: string, picked: readonly string[]): string[] => {
  if (group.pick === 'several') return picked.includes(choiceId) ? picked.filter((x) => x !== choiceId) : [...picked, choiceId];
  return [...picked.filter((x) => !group.choices.some((c) => c.id === x)), choiceId];
};
/** Every "pick one" group has its choice. The server checks the same. */
export const choicesComplete = (groups: readonly OptionGroup[], picked: readonly string[]): boolean =>
  groups.every((g) => g.pick === 'several' || g.choices.filter((c) => c.id !== undefined && picked.includes(c.id)).length === 1);
const chosenOf = (groups: readonly OptionGroup[], picked: readonly string[]) => groups.flatMap((g) => g.choices.filter((c) => c.id !== undefined && picked.includes(c.id)));
export const extrasMinor = (groups: readonly OptionGroup[], picked: readonly string[]): number => chosenOf(groups, picked).reduce((sum, c) => sum + c.extraMinor, 0);
export const choiceTitles = (groups: readonly OptionGroup[], picked: readonly string[]): string => chosenOf(groups, picked).map((c) => c.title).join(', ');
''')

p.create('packages/types/src/shopMoney.test.ts', '''import { afterEach, describe, expect, it } from 'vitest';
import { convertMinor, currencyLabel, currencyName, formatTotals } from './money';
import { setCountrySettings } from './countrySettings';
import { toOrderView, OrderRowSchema, friendlyOrderError } from './orderView';

afterEach(() => setCountrySettings(null));
describe('amounts in more than one currency', () => {
  it('lists each total and never adds them', () => {
    expect(formatTotals([{ currency: 'THB', amount_minor: 120000 }, { currency: 'JPY', amount_minor: 500 }])).toBe('฿1,200 · ¥500');
    expect(formatTotals([], 'USD')).toBe('$0');
  });
  it('converts only with both rates, using the decimals of each currency', () => {
    const rates = new Map([['USD', 1], ['THB', 32], ['JPY', 160]]);
    expect(convertMinor(3200, 'THB', 'JPY', rates)).toBe(160);
    expect(convertMinor(100, 'USD', 'THB', rates)).toBe(3200);
    expect(convertMinor(100, 'EUR', 'THB', rates)).toBeNull();
    expect(convertMinor(100, 'EUR', 'EUR', rates)).toBe(100);
  });
  it('names a currency for a list', () => {
    expect(currencyName('USD')).toBe('USD ($)');
    expect(currencyLabel('JPY')).toBe('JPY');
  });
  it('an order keeps its own currency', () => {
    const row = OrderRowSchema.parse({ id: '00000000-0000-4000-8000-000000000001', vendor_id: '00000000-0000-4000-8000-000000000002', customer_id: '00000000-0000-4000-8000-000000000003', status: 'done', locked_price_minor: 5, currency: 'USD',
      approved_extras_minor: 0, payment_method: 'cash', booked_start: null, booked_end: null, proof_photo_count: 0, created_at: '2026-01-01T00:00:00Z' });
    expect(toOrderView(row).currency).toBe('USD');
  });
  it('the server answers are explained', () => {
    expect(friendlyOrderError('your franchise sets this')).toBe('Your franchise sets this.');
    expect(friendlyOrderError('enter the price in the shop currency')).toBe('Type the price again in your shop currency.');
  });
});
''')

p.create('supabase/migrations/0111_shop_currency.sql', '''-- Shop currency (MASTER_PLAN "Vendors of every kind, control levels"; decided 2026-12-30 by the user, replaces "a Vendor's currency is the one of their Country").
-- Master: the currencies a Country offers (Currencies offered), its default, and the exchange rates. Franchise: the default for its vendors and whether
-- they may change it (Vendor may change currency). Vendor: the shop's own currency, from the offered ones. The higher level wins.
-- One currency per shop. Orders keep the currency they were placed in. A change never converts a price: every item is hidden until its price is saved again.
-- Exchange rates only compare shops (Lowest price, the price filter, the "about" amount). They never charge anyone.

-- ===== Currencies: decimals and exchange rates =====
-- ISO 4217 decimals. Keep the two lists the same as packages/types/src/money.ts (a test compares them).
create function app.currency_digits(p_currency text) returns integer language sql immutable set search_path = public as $$
  select case when p_currency in ('BIF','CLP','DJF','GNF','ISK','JPY','KMF','KRW','PYG','RWF','UGX','UYI','VND','VUV','XAF','XOF','XPF') then 0
              when p_currency in ('BHD','IQD','JOD','KWD','LYD','OMR','TND') then 3 else 2 end
$$;

create table exchange_rates (
  currency char(3) primary key check (currency ~ '^[A-Z]{3}$'),
  per_usd numeric not null check (per_usd > 0),  -- how much of this currency one US dollar is worth
  updated_at timestamptz not null default now(),
  updated_by uuid references profiles(id) on delete set null
);
alter table exchange_rates enable row level security;
create policy exchange_rates_read on exchange_rates for select to anon, authenticated using (true);
grant select on exchange_rates to anon, authenticated;
revoke insert, update, delete on exchange_rates from anon, authenticated;
insert into exchange_rates (currency, per_usd) values ('USD', 1);

-- p_per_usd null removes the rate.
create function public.set_exchange_rate(p_currency text, p_per_usd numeric) returns void language plpgsql security definer set search_path = public as $$
declare c text := upper(btrim(coalesce(p_currency, '')));
begin
  if not app.is_master() then raise exception 'only the master account can do this'; end if;
  if c !~ '^[A-Z]{3}$' then raise exception 'the currency must be three capital letters, for example THB'; end if;
  if c = 'USD' then raise exception 'the US dollar is the base of every rate'; end if;
  if p_per_usd is null then delete from exchange_rates where currency = c; return; end if;
  if p_per_usd <= 0 or p_per_usd > 10000000 then raise exception 'the exchange rate must be above zero'; end if;
  insert into exchange_rates (currency, per_usd, updated_by) values (c, p_per_usd, auth.uid())
  on conflict (currency) do update set per_usd = excluded.per_usd, updated_at = now(), updated_by = excluded.updated_by;
end $$;
revoke all on function public.set_exchange_rate(text, numeric) from public, anon;
grant execute on function public.set_exchange_rate(text, numeric) to authenticated;

-- An amount in another currency, both in minor units; null when a rate is missing. For comparing only.
create function app.convert_minor(p_minor bigint, p_from text, p_to text) returns bigint language sql stable security definer set search_path = public as $$
  select case when p_from = p_to then p_minor else
    (select round(p_minor / power(10::numeric, app.currency_digits(p_from)) / f.per_usd * t.per_usd * power(10::numeric, app.currency_digits(p_to)))::bigint
     from exchange_rates f, exchange_rates t where f.currency = p_from and t.currency = p_to) end
$$;
revoke all on function app.convert_minor(bigint, text, text) from public, anon, authenticated;

-- ===== Master: Currencies offered in a Country =====
create table country_currencies (
  country_id uuid not null references countries(id) on delete cascade,
  currency char(3) not null check (currency ~ '^[A-Z]{3}$'),
  position integer not null default 0,
  primary key (country_id, currency)
);
insert into country_currencies (country_id, currency) select id, currency from countries;
alter table country_currencies enable row level security;
create policy country_currencies_read on country_currencies for select to anon, authenticated using (true);
grant select on country_currencies to anon, authenticated;
revoke insert, update, delete on country_currencies from anon, authenticated;

-- The Country's default currency is always offered (same pattern as country_languages, 0082).
create function app.sync_country_currencies() returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into country_currencies (country_id, currency, position)
  values (new.id, new.currency, coalesce((select max(position) + 1 from country_currencies where country_id = new.id), 0)) on conflict do nothing;
  return new;
end $$;
revoke all on function app.sync_country_currencies() from public, anon, authenticated;
create trigger countries_currency_sync after insert or update of currency on countries for each row execute function app.sync_country_currencies();

create function app.currency_offered(p_franchise uuid, p_currency text) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from country_currencies cc where cc.country_id = (app.country_for(p_franchise)).id and cc.currency = p_currency)
$$;
revoke all on function app.currency_offered(uuid, text) from public, anon, authenticated;

-- The currencies a franchise and its vendors may pick from, and which one is the Country's own (same idea as languages_for_franchise, 0081).
create function public.currencies_for_franchise(p_franchise uuid) returns table (currency char(3), is_default boolean) language sql stable security definer set search_path = public as $$
  select cc.currency, cc.currency = c.currency from countries c join country_currencies cc on cc.country_id = c.id
  where c.id = (app.country_for(p_franchise)).id and (app.is_master() or app.is_staff_of(p_franchise)) order by cc.position, cc.currency
$$;
revoke all on function public.currencies_for_franchise(uuid) from public, anon;
grant execute on function public.currencies_for_franchise(uuid) to authenticated;

create function public.set_country_currencies(p_country uuid, p_codes text[]) returns void language plpgsql security definer set search_path = public as $$
declare c countries%rowtype; used text;
begin
  if not app.is_master() then raise exception 'only the master account can do this'; end if;
  select * into c from countries where id = p_country;
  if c.id is null then raise exception 'country not found'; end if;
  if exists (select 1 from unnest(coalesce(p_codes, '{}')) x where x !~ '^[A-Z]{3}$') then raise exception 'the currency must be three capital letters, for example THB'; end if;
  if not (c.currency = any(coalesce(p_codes, '{}'))) then raise exception 'the default currency of a country is always offered'; end if;
  select v.currency into used from vendors v where (app.country_for(v.franchise_id)).id = p_country and not (v.currency = any(p_codes)) limit 1;
  if used is not null then raise exception 'shops still use %: change their Shop currency first', used; end if;
  select f.default_currency into used from franchises f where (app.country_for(f.id)).id = p_country and f.default_currency is not null and not (f.default_currency = any(p_codes)) limit 1;
  if used is not null then raise exception 'a franchise still uses % as its default currency', used; end if;
  delete from country_currencies where country_id = p_country;
  insert into country_currencies (country_id, currency, position) select p_country, x.c, min(x.i)::integer from unnest(p_codes) with ordinality as x(c, i) group by x.c;
end $$;
revoke all on function public.set_country_currencies(uuid, text[]) from public, anon;
grant execute on function public.set_country_currencies(uuid, text[]) to authenticated;

-- A Country's currency is now only the default for new shops, so it may change: existing shops keep their own.
create or replace function app.countries_check() returns trigger language plpgsql security definer set search_path = public as $$
begin
  begin
    perform now() at time zone new.time_zone;
  exception when others then
    raise exception 'unknown time zone: %', new.time_zone;
  end;
  return new;
end $$;

-- ===== Franchise: default currency, and whether vendors may change theirs =====
alter table franchises
  add column default_currency char(3) check (default_currency ~ '^[A-Z]{3}$'),  -- null = the Country's
  add column vendors_may_change_currency boolean not null default true;

create function app.franchise_currency(p_franchise uuid) returns text language sql stable security definer set search_path = public as $$
  select coalesce((select f.default_currency from franchises f where f.id = p_franchise), (app.country_for(p_franchise)).currency)::text
$$;
revoke all on function app.franchise_currency(uuid) from public, anon, authenticated;

create function public.set_franchise_currency(p_franchise uuid, p_currency text, p_vendors_may boolean) returns void language plpgsql security definer set search_path = public as $$
begin
  if not (app.is_master() or app.is_staff_of(p_franchise)) then raise exception 'not allowed'; end if;
  if p_currency is not null and not app.currency_offered(p_franchise, p_currency) then raise exception 'this currency is not offered here'; end if;
  update franchises set default_currency = p_currency, vendors_may_change_currency = coalesce(p_vendors_may, true) where id = p_franchise;
  if not found then raise exception 'franchise not found'; end if;
end $$;
revoke all on function public.set_franchise_currency(uuid, text, boolean) from public, anon;
grant execute on function public.set_franchise_currency(uuid, text, boolean) to authenticated;

-- ===== A record of what a franchise or the Master changed on a shop =====
create table shop_changes (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  vendor_id uuid not null references vendors(id) on delete cascade,
  changed_by uuid references profiles(id) on delete set null,
  level text not null check (level in ('vendor', 'franchise', 'master')),
  what text not null,
  before jsonb,
  after jsonb,
  created_at timestamptz not null default now()
);
create index shop_changes_vendor_idx on shop_changes (vendor_id, created_at desc);
alter table shop_changes enable row level security;
create policy shop_changes_read on shop_changes for select to authenticated using (vendor_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
revoke insert, update, delete on shop_changes from anon, authenticated;

-- Who the caller is for shop v: 'master', 'franchise', 'vendor', or null when they may not touch it.
create function app.shop_level(v vendors) returns text language sql stable security definer set search_path = public as $$
  select case when app.is_master() then 'master' when app.is_staff_of(v.franchise_id) then 'franchise' when v.id = auth.uid() then 'vendor' end
$$;
revoke all on function app.shop_level(vendors) from public, anon, authenticated;

-- ===== Vendor: the Shop currency =====
alter table vendors add column currency char(3) check (currency ~ '^[A-Z]{3}$');
alter table vendors disable trigger user;
update vendors set currency = app.franchise_currency(franchise_id);
alter table vendors enable trigger user;
alter table vendors alter column currency set not null;

-- A new shop starts with its franchise's default; a draft shop routed to a territory that does not offer its currency gets that territory's default.
-- The name sorts after vendors_z_route, which may change the franchise in the same update.
create function app.vendor_currency() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.currency is null or (tg_op = 'UPDATE' and new.franchise_id <> old.franchise_id and not app.currency_offered(new.franchise_id, new.currency)) then
    new.currency := app.franchise_currency(new.franchise_id);
  end if;
  if new.currency is null then raise exception 'no country is set up yet: add one under Country settings'; end if;
  return new;
end $$;
revoke all on function app.vendor_currency() from public, anon, authenticated;
create trigger vendors_zz_currency before insert or update on vendors for each row execute function app.vendor_currency();

-- When the currency of a shop changes, by hand or by routing: its prices are in the old currency, so they are taken off sale until they are saved again.
create function app.vendor_currency_changed() returns trigger language plpgsql security definer set search_path = public as $$
begin
  update offers set active = false where vendor_id = new.id and active and currency <> new.currency;
  update vendor_coupons set active = false where vendor_id = new.id and active and currency <> new.currency and (amount_off_minor is not null or min_total_minor > 0);
  update vendor_coupons set currency = new.currency where vendor_id = new.id and amount_off_minor is null and min_total_minor = 0;
  return new;
end $$;
revoke all on function app.vendor_currency_changed() from public, anon, authenticated;
create trigger vendors_zz_currency_changed after update on vendors for each row when (old.currency is distinct from new.currency) execute function app.vendor_currency_changed();

-- A territory moved to another Country: a default the new Country does not offer goes back to that Country's, and so do shops without items.
-- A shop with items keeps its currency (its prices are typed in it) until it is changed by hand.
create function app.franchise_country_changed() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.default_currency is not null and not app.currency_offered(new.id, new.default_currency) then update franchises set default_currency = null where id = new.id; end if;
  update vendors v set currency = app.franchise_currency(new.id)
    where v.franchise_id = new.id and not app.currency_offered(new.id, v.currency) and not exists (select 1 from offers o where o.vendor_id = v.id and o.removed_at is null);
  return new;
end $$;
revoke all on function app.franchise_country_changed() from public, anon, authenticated;
create trigger franchises_country_changed after update of country_id on franchises for each row when (old.country_id is distinct from new.country_id) execute function app.franchise_country_changed();
grant select (currency) on vendors to anon, authenticated;
grant select (currency) on offers to anon, authenticated;

create function public.set_shop_currency(p_currency text, p_vendor uuid default null) returns void language plpgsql security definer set search_path = public as $$
declare v vendors%rowtype; lvl text; c text := upper(btrim(coalesce(p_currency, '')));
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into v from vendors where id = coalesce(p_vendor, auth.uid()) for update;
  lvl := case when v.id is not null then app.shop_level(v) end;
  if lvl is null then raise exception 'not allowed'; end if;
  if lvl = 'vendor' and not (select f.vendors_may_change_currency from franchises f where f.id = v.franchise_id) then raise exception 'your franchise sets this'; end if;
  if not app.currency_offered(v.franchise_id, c) then raise exception 'this currency is not offered here'; end if;
  if c = v.currency then return; end if;
  if exists (select 1 from request_offers o join service_requests r on r.id = o.request_id where o.vendor_id = v.id and o.status = 'offered' and r.status = 'open' and r.expires_at > now()) then
    raise exception 'you have a price waiting on a request: try again in a few minutes';
  end if;
  update vendors set currency = c where id = v.id;
  insert into shop_changes (franchise_id, vendor_id, changed_by, level, what, before, after) values (v.franchise_id, v.id, auth.uid(), lvl, 'currency', to_jsonb(v.currency), to_jsonb(c));
  if lvl <> 'vendor' then perform app.queue_message(v.id, 'shop.currency_changed', jsonb_build_object('before', v.currency, 'after', c)); end if;
end $$;
revoke all on function public.set_shop_currency(text, uuid) from public, anon;
grant execute on function public.set_shop_currency(text, uuid) to authenticated;

-- What the vendor app needs to show the choice: the shop's currency, the offered ones, and whether the vendor may change it.
create function public.my_shop_currency() returns jsonb language sql stable security definer set search_path = public as $$
  select jsonb_build_object('currency', v.currency, 'may_change', f.vendors_may_change_currency,
    'offered', (select coalesce(jsonb_agg(cc.currency order by cc.position, cc.currency), '[]'::jsonb) from country_currencies cc where cc.country_id = (app.country_for(v.franchise_id)).id))
  from vendors v join franchises f on f.id = v.franchise_id where v.id = auth.uid()
$$;
revoke all on function public.my_shop_currency() from public, anon;
grant execute on function public.my_shop_currency() to authenticated;

insert into message_templates (key, title_en, body_en) values
  ('shop.currency_changed', 'Your shop currency was changed', 'Your franchise changed it from {before} to {after}. Your items are hidden until you save their new prices.');
insert into message_template_texts (key, language_code, title, body, source) values
  ('shop.currency_changed', 'th', 'สกุลเงินของร้านคุณถูกเปลี่ยน', 'แฟรนไชส์ของคุณเปลี่ยนจาก {before} เป็น {after} รายการของคุณจะถูกซ่อนจนกว่าคุณจะบันทึกราคาใหม่', 'typed');

-- ===== Offers, coupons, orders and requests carry a currency =====
-- An offer can only be on sale in the shop's currency. (0072 used the Country's currency.)
create or replace function app.set_money_currency() returns trigger language plpgsql security definer set search_path = public as $$
begin
  select v.currency into new.currency from vendors v where v.id = new.vendor_id;
  return new;
end $$;
create function app.offer_currency_guard() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.active and new.currency is distinct from (select v.currency from vendors v where v.id = new.vendor_id) then raise exception 'enter the price in the shop currency'; end if;
  return new;
end $$;
revoke all on function app.offer_currency_guard() from public, anon, authenticated;
create trigger offers_currency_guard before update on offers for each row execute function app.offer_currency_guard();

alter table vendor_coupons add column currency char(3);
update vendor_coupons c set currency = v.currency from vendors v where v.id = c.vendor_id;
alter table vendor_coupons alter column currency set not null;
create function app.coupon_currency() returns trigger language plpgsql security definer set search_path = public as $$
declare cur text;
begin
  select v.currency into cur from vendors v where v.id = new.vendor_id;
  if tg_op = 'INSERT' or (new.amount_off_minor is null and new.min_total_minor = 0) then new.currency := cur;
  elsif new.active and new.currency <> cur then raise exception 'this coupon is in another currency: make a new one';
  end if;
  return new;
end $$;
revoke all on function app.coupon_currency() from public, anon, authenticated;
create trigger vendor_coupons_currency before insert or update on vendor_coupons for each row execute function app.coupon_currency();

-- Same as 0015, plus: the currency of an order is as locked as its price.
create or replace function app.enforce_order_rules() returns trigger language plpgsql set search_path = public as $$
declare
  caller uuid := auth.uid();
  internal boolean := coalesce(current_setting('app.order_internal', true), '') = '1';
begin
  if caller is not null and not app.is_master() and not internal then
    if new.customer_id is distinct from old.customer_id or new.vendor_id is distinct from old.vendor_id
       or new.franchise_id is distinct from old.franchise_id or new.booked_start is distinct from old.booked_start
       or new.booked_end is distinct from old.booked_end or new.payment_method is distinct from old.payment_method
       or new.rounded_lat is distinct from old.rounded_lat or new.rounded_lng is distinct from old.rounded_lng
       or new.created_at is distinct from old.created_at
       or new.cancelled_at is distinct from old.cancelled_at or new.cancelled_by is distinct from old.cancelled_by
       or new.cancel_reason is distinct from old.cancel_reason or new.reschedule_count is distinct from old.reschedule_count
       or new.completion_confirmed_at is distinct from old.completion_confirmed_at or new.completion_method is distinct from old.completion_method
       or new.vendor_paid_at is distinct from old.vendor_paid_at or new.customer_paid_confirmed_at is distinct from old.customer_paid_confirmed_at
       or new.fulfilment is distinct from old.fulfilment or new.coupon_code is distinct from old.coupon_code or new.discount_minor is distinct from old.discount_minor then
      raise exception 'order details are fixed; cancel and place a new order';
    end if;
  end if;
  if new.approved_extras_minor is distinct from old.approved_extras_minor and pg_trigger_depth() < 2 then
    raise exception 'extras change only through customer approval';
  end if;
  if caller is not null and caller = old.customer_id and caller <> old.vendor_id and not app.is_master() and not internal then
    if new.status is distinct from old.status and new.status <> 'cancelled' then
      raise exception 'customers may only cancel an order';
    end if;
    if new.proof_photo_count is distinct from old.proof_photo_count then
      raise exception 'customers cannot change proof photos';
    end if;
  end if;
  if new.status is distinct from old.status then
    if not (
      (old.status = 'requested'  and new.status in ('accepted','cancelled')) or
      (old.status = 'accepted'   and new.status in ('on_the_way','started','cancelled')) or
      (old.status = 'on_the_way' and new.status in ('arrived','cancelled')) or
      (old.status = 'arrived'    and new.status in ('started','cancelled')) or
      (old.status = 'started'    and new.status in ('done','cancelled'))
    ) then
      raise exception 'illegal order transition % -> %', old.status, new.status;
    end if;
    if new.status = 'done' and new.proof_photo_count < 1 then
      raise exception 'proof photo required to mark done';
    end if;
    if new.status = 'cancelled' then
      new.cancelled_at := now();
      if not internal then
        new.cancelled_by := caller;
        new.cancel_reason := case when caller = old.vendor_id then 'vendor' when caller = old.customer_id then 'customer' else 'staff' end;
      end if;
    end if;
  end if;
  if new.locked_price_minor is distinct from old.locked_price_minor or new.currency is distinct from old.currency then
    raise exception 'price is locked';
  end if;
  return new;
end $$;

-- Request now: the budget is in the customer's Country currency, each answer in the shop's.
alter table service_requests add column currency char(3);
update service_requests set currency = (app.country_for(franchise_id)).currency;
alter table service_requests alter column currency set not null;
alter table request_offers add column currency char(3);
update request_offers o set currency = v.currency from vendors v where v.id = o.vendor_id;
alter table request_offers alter column currency set not null;
create function app.request_currency() returns trigger language plpgsql security definer set search_path = public as $$
begin
  new.currency := (app.country_for(new.franchise_id)).currency;
  return new;
end $$;
revoke all on function app.request_currency() from public, anon, authenticated;
create trigger service_requests_currency before insert on service_requests for each row execute function app.request_currency();
create trigger request_offers_currency before insert or update of price_minor on request_offers for each row execute function app.set_money_currency();

-- Same as 0110, plus the currency of the price.
create or replace function app.write_offer(v vendors, o jsonb) returns uuid language plpgsql security definer set search_path = public as $$
declare
  oid uuid := nullif(o->>'id', '')::uuid;
  old offers%rowtype;
  kind text;
  cur text := nullif(o->>'currency', '');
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
  -- The app says which currency the price was typed in. After a change of the shop currency an old price must be typed again, never reused.
  if coalesce(cur, old.currency, v.currency) <> v.currency then raise exception 'enter the price in the shop currency'; end if;
  kind := coalesce(nullif(o->>'type', ''), old.type::text, 'service');
  if kind not in ('service', 'product') then raise exception 'unknown item type'; end if;
  dur := case when kind = 'product' then null else nullif(o->>'durationMinutes', '')::integer end;

  if oid is not null then
    update offers set type = kind::app.offer_type, title = btrim(o->>'title'), price_minor = (o->>'priceMinor')::integer,
      discount_price_minor = disc, discount_ends_on = disc_end,
      price_is_from = coalesce((o->>'priceIsFrom')::boolean, false), duration_minutes = dur,
      service_location = (o->>'serviceLocation')::app.service_location, payment_methods = pays,
      active = coalesce((o->>'active')::boolean, true), category_id = v.category_id, currency = v.currency,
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

-- Same as 0110, plus the shop currency.
create or replace function public.public_shop(p_vendor uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare v vendors%rowtype; r jsonb; hide boolean;
begin
  select * into v from vendors where id = p_vendor and approved and published;
  if v.id is null then return null; end if;
  select coalesce(c.privacy_level = 'private', false) into hide from categories c where c.id = v.category_id;
  select jsonb_build_object(
    'id', v.id, 'shop_name', v.shop_name, 'description', case when hide then null else v.description end, 'address', case when hide then null else v.address end,
    'comes_to_you', v.comes_to_you, 'verified', v.verified, 'founding', v.founding_at is not null, 'theme_color', public.shop_theme(v.id), 'currency', v.currency,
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

-- Same as 0006, plus the currency of the budget.
drop function public.open_requests_for_vendor();
create function public.open_requests_for_vendor()
returns table (id uuid, category_id uuid, note text, budget_minor integer, payment_method app.payment_method,
               rounded_lat double precision, rounded_lng double precision, distance_m integer, created_at timestamptz, expires_at timestamptz,
               my_offer_status app.request_offer_status, my_offer_id uuid, currency char(3))
language sql stable security definer set search_path = public as $$
  select r.id, r.category_id, r.note, r.budget_minor, r.payment_method, r.rounded_lat, r.rounded_lng,
         round(app.distance_m(v.lat, v.lng, r.rounded_lat, r.rounded_lng))::integer, r.created_at, r.expires_at, o.status, o.id, r.currency
  from service_requests r
  join vendors v on v.id = auth.uid()
  left join request_offers o on o.request_id = r.id and o.vendor_id = v.id
  where app.vendor_can_answer(v.id, r.id)
  order by r.created_at desc
$$;
revoke all on function public.open_requests_for_vendor() from public, anon;
grant execute on function public.open_requests_for_vendor() to authenticated;

-- Same as 0006, plus the currency of each answer; the cheapest is found with the exchange rates.
drop function public.request_offers_for(uuid);
create function public.request_offers_for(p_request uuid)
returns table (id uuid, vendor_id uuid, shop_name text, price_minor integer, eta_minutes integer, distance_m integer, created_at timestamptz, currency char(3))
language sql stable security definer set search_path = public as $$
  select o.id, o.vendor_id, v.shop_name, o.price_minor, o.eta_minutes,
         case when v.lat is null then null else round(app.distance_m(v.lat, v.lng, r.rounded_lat, r.rounded_lng))::integer end, o.created_at, o.currency
  from request_offers o
  join service_requests r on r.id = o.request_id
  join vendors v on v.id = o.vendor_id
  where o.request_id = p_request and o.status = 'offered' and r.customer_id = auth.uid()
  order by app.convert_minor(o.price_minor, o.currency, r.currency) nulls last, o.price_minor, o.eta_minutes
$$;
revoke all on function public.request_offers_for(uuid) from public, anon;
grant execute on function public.request_offers_for(uuid) to authenticated;

-- Same as 0074, plus the currency of the item.
create or replace function public.offer_cards(p_lat double precision default null, p_lng double precision default null, p_limit integer default null) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare c countries; cap integer;
begin
  c := app.country_for(app.my_franchise());
  if c.id is null or not c.offer_cards_enabled then return '[]'::jsonb; end if;
  cap := least(coalesce(p_limit, c.offer_cards_limit), c.offer_cards_limit);
  return coalesce((select jsonb_agg(to_jsonb(r) order by r.distance_m nulls last, r.discount_percent desc, r.offer_id) from (
    select * from (
      select d.offer_id, d.vendor_id, d.shop_name, d.title, d.price_minor, d.discount_price_minor, d.discount_ends_on, d.photo_path, d.discount_percent,
             (select f.currency from offers f where f.id = d.offer_id) as currency,
             case when p_lat is null or p_lng is null or d.lat is null or d.lng is null then null
                  else round((2 * 6371000 * asin(sqrt(least(1, power(sin(radians(d.lat - p_lat) / 2), 2) + cos(radians(p_lat)) * cos(radians(d.lat)) * power(sin(radians(d.lng - p_lng) / 2), 2)))))::numeric) end as distance_m
      from app.live_discounts d where d.country_id = c.id) q
    order by q.distance_m nulls last, q.discount_percent desc, q.offer_id limit cap) r), '[]'::jsonb);
end $$;

-- Same as 0020, but the smallest order of a rule is in the Country's currency, so an order in another currency is converted first.
-- Without an exchange rate the order cannot be compared and the rule does not pay.
create or replace function app.award(p_user uuid, p_action text, p_audience text, p_order uuid default null) returns void
language plpgsql security definer set search_path = public as $$
declare
  coin uuid; r reward_rules%rowtype; tag text := 'reward:' || p_action; held boolean; f uuid;
  v_total integer; v_rating integer; v_given integer;
begin
  select id into coin from token_types where code = 'COIN' and earnable;
  if coin is null then return; end if;
  select franchise_id into f from profiles where id = p_user;
  select * into r from reward_rules
    where active and action = p_action and audience = p_audience and (franchise_id is null or franchise_id = f)
      and (starts_at is null or starts_at <= now()) and (ends_at is null or ends_at > now())
    order by franchise_id is null
    limit 1;
  if r.id is null or (r.coins <= 0 and r.xp <= 0 and r.badge_code is null) then return; end if;
  if r.min_order_minor is not null then
    select app.convert_minor(o.locked_price_minor + o.approved_extras_minor, o.currency, (app.country_for(o.franchise_id)).currency) into v_total from orders o where o.id = p_order;
    if v_total is null or v_total < r.min_order_minor then return; end if;
  end if;
  if r.min_rating is not null then
    select rv.rating into v_rating from reviews rv where rv.order_id = p_order;
    if v_rating is null or v_rating < r.min_rating then return; end if;
  end if;
  if r.once_per_user and exists (select 1 from token_ledger where user_id = p_user and reason = tag and status <> 'reversed') then return; end if;
  if r.daily_cap is not null and (select count(*) from token_ledger where user_id = p_user and reason = tag and status <> 'reversed' and created_at >= date_trunc('day', now())) >= r.daily_cap then return; end if;
  if r.weekly_cap is not null and (select count(*) from token_ledger where user_id = p_user and reason = tag and status <> 'reversed' and created_at >= date_trunc('week', now())) >= r.weekly_cap then return; end if;
  if r.budget_coins is not null then
    select coalesce(sum(amount), 0) into v_given from token_ledger where rule_id = r.id and status <> 'reversed';
    if v_given + r.coins > r.budget_coins then return; end if;
  end if;
  if (select count(*) from token_ledger where user_id = p_user and reason like 'reward:%' and status <> 'reversed' and created_at >= date_trunc('day', now())) >= 20 then
    perform app.flag_reward(p_user, 'daily_limit', p_action);
    return;
  end if;
  if r.coins > 0 or r.xp > 0 then
    held := r.hold_days > 0 and p_order is not null;
    insert into token_ledger (user_id, token_type_id, amount, fiat_value_minor, reason, status, release_at, order_id, xp, rule_id)
    values (p_user, coin, r.coins, 0, tag, case when held then 'pending' else 'granted' end, case when held then now() + (r.hold_days || ' days')::interval end, p_order, r.xp, r.id);
    if not held then perform app.add_xp(p_user, r.xp); end if;
  end if;
  if r.badge_code is not null then
    insert into user_badges (user_id, badge_code, rule_id) values (p_user, r.badge_code, r.id) on conflict do nothing;
  end if;
end $$;

-- Totals per currency, never added together: [{"currency": "THB", "amount_minor": 123}, ...], the largest number of orders first.
create function app.money_totals(p_currencies text[], p_amounts bigint[]) returns jsonb language sql immutable set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('currency', t.c, 'amount_minor', t.s) order by t.n desc, t.c), '[]'::jsonb)
  from (select x.c, sum(x.a)::bigint as s, count(*) as n from unnest(p_currencies, p_amounts) as x(c, a) group by x.c) t
$$;
revoke all on function app.money_totals(text[], bigint[]) from public, anon, authenticated;

-- Same as 0029, but every amount is a list with one total per currency. The daily chart is in the shop's currency of today.
create or replace function public.my_earnings(p_days integer default 30) returns jsonb language plpgsql stable security definer set search_path = public as $$
declare uid uuid := auth.uid(); tz text; today date; n integer := least(greatest(coalesce(p_days, 30), 1), 90); r jsonb; pro boolean; cur text;
begin
  if uid is null then raise exception 'sign in first'; end if;
  select f.timezone, v.currency into tz, cur from vendors v join franchises f on f.id = v.franchise_id where v.id = uid;
  if tz is null then raise exception 'only providers can see earnings'; end if;
  today := (now() at time zone tz)::date;
  pro := app.is_pro(uid);
  with done as (
    select o.id, o.locked_price_minor + o.approved_extras_minor as amount, o.currency::text as currency, (coalesce(o.booked_start, o.created_at) at time zone tz)::date as day
    from orders o where o.vendor_id = uid and o.status = 'done'
  ), visits as (
    select day, visits from shop_visits where vendor_id = uid and day > today - n
  )
  select jsonb_build_object(
    'today', (select jsonb_build_object('jobs', count(*), 'amounts', app.money_totals(array_agg(currency), array_agg(amount::bigint))) from done where day = today),
    'week', (select jsonb_build_object('jobs', count(*), 'amounts', app.money_totals(array_agg(currency), array_agg(amount::bigint))) from done where day > today - 7),
    'month', (select jsonb_build_object('jobs', count(*), 'amounts', app.money_totals(array_agg(currency), array_agg(amount::bigint))) from done where day > today - 30),
    'total', (select jsonb_build_object('jobs', count(*), 'amounts', app.money_totals(array_agg(currency), array_agg(amount::bigint))) from done),
    'cancelled_month', (select count(*) from orders o where o.vendor_id = uid and o.status = 'cancelled' and (coalesce(o.booked_start, o.created_at) at time zone tz)::date > today - 30),
    'pro', pro, 'currency', cur,
    'days', case when not pro then '[]'::jsonb else coalesce((select jsonb_agg(jsonb_build_object('day', g.d, 'jobs', coalesce(x.jobs, 0), 'amount_minor', coalesce(x.amount, 0), 'visits', coalesce(vi.visits, 0)) order by g.d)
                      from generate_series(today - (n - 1), today, interval '1 day') as g(d)
                      left join (select day, count(*) as jobs, sum(amount) filter (where currency = cur) as amount from done group by day) x on x.day = g.d::date
                      left join visits vi on vi.day = g.d::date), '[]'::jsonb) end,
    'visits_month', case when not pro then 0 else coalesce((select sum(visits) from shop_visits where vendor_id = uid and day > today - 30), 0) end,
    'best_sellers', case when not pro then '[]'::jsonb else coalesce((select jsonb_agg(b order by (b->>'quantity')::int desc, b->>'title') from (
        select jsonb_build_object('title', i.title, 'quantity', sum(i.quantity), 'amounts', app.money_totals(array_agg(o.currency::text), array_agg(i.price_minor::bigint * i.quantity))) as b
        from order_items i join orders o on o.id = i.order_id where o.vendor_id = uid and o.status = 'done' group by i.title order by sum(i.quantity) desc, i.title limit 5) s), '[]'::jsonb) end
  ) into r;
  return r;
end $$;

-- Same as 0029, with what each customer spent per currency.
create or replace function public.my_customers() returns jsonb language plpgsql stable security definer set search_path = public as $$
declare uid uuid := auth.uid(); r jsonb;
begin
  if uid is null or not exists (select 1 from vendors where id = uid) then raise exception 'only providers can see customers'; end if;
  if not app.is_pro(uid) then raise exception 'this is a Pro feature'; end if;
  select coalesce(jsonb_agg(c order by c->>'last_order_at' desc), '[]'::jsonb) into r from (
    select jsonb_build_object(
      'customer_id', o.customer_id, 'name', coalesce(nullif(btrim(p.display_name), ''), ''), 'jobs', count(*),
      'spent', app.money_totals(array_agg(o.currency::text), array_agg((o.locked_price_minor + o.approved_extras_minor)::bigint)), 'last_order_at', max(coalesce(o.booked_start, o.created_at)),
      'last_reminder_at', rr.sent_at,
      'can_remind', (rr.sent_at is null or rr.sent_at <= now() - interval '14 days')
                    and not exists (select 1 from user_blocks b where (b.blocker_id = o.customer_id and b.blocked_id = uid) or (b.blocker_id = uid and b.blocked_id = o.customer_id))
    ) as c
    from orders o join profiles p on p.id = o.customer_id
    left join rebook_reminders rr on rr.vendor_id = uid and rr.customer_id = o.customer_id
    where o.vendor_id = uid and o.status = 'done'
    group by o.customer_id, p.display_name, rr.sent_at
    order by max(coalesce(o.booked_start, o.created_at)) desc limit 200) s;
  return r;
end $$;

-- Same as 0007, but the value of finished orders is one total per currency.
drop function public.franchise_stats(uuid);
create function public.franchise_stats(p_franchise uuid)
returns table (vendors_total integer, vendors_pending integer, vendors_approved integer, vendors_online integer, customers integer,
               orders_30d integer, orders_done_30d integer, gross_done_30d jsonb)
language plpgsql stable security definer set search_path = public as $$
begin
  if not (app.is_master() or (p_franchise is not null and app.is_staff_of(p_franchise))) then raise exception 'not allowed'; end if;
  return query select
    (select count(*)::integer from vendors v where p_franchise is null or v.franchise_id = p_franchise),
    (select count(*)::integer from vendors v where v.approval_status = 'pending' and (p_franchise is null or v.franchise_id = p_franchise)),
    (select count(*)::integer from vendors v where v.approved and (p_franchise is null or v.franchise_id = p_franchise)),
    (select count(*)::integer from vendors v where v.online and (p_franchise is null or v.franchise_id = p_franchise)),
    (select count(*)::integer from profiles p where p.role = 'customer' and (p_franchise is null or p.franchise_id = p_franchise)),
    (select count(*)::integer from orders o where o.created_at >= now() - interval '30 days' and (p_franchise is null or o.franchise_id = p_franchise)),
    (select count(*)::integer from orders o where o.status = 'done' and o.created_at >= now() - interval '30 days' and (p_franchise is null or o.franchise_id = p_franchise)),
    (select app.money_totals(array_agg(o.currency::text), array_agg((o.locked_price_minor + o.approved_extras_minor)::bigint)) from orders o where o.status = 'done' and o.created_at >= now() - interval '30 days' and (p_franchise is null or o.franchise_id = p_franchise));
end $$;
revoke all on function public.franchise_stats(uuid) from public, anon;
grant execute on function public.franchise_stats(uuid) to authenticated;

-- Same as 0022, plus the currency of each order.
create or replace function public.export_my_data() returns jsonb
language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid();
begin
  if u is null then raise exception 'sign in first'; end if;
  return jsonb_build_object(
    'exported_at', now(),
    'profile', (select to_jsonb(p) - 'franchise_id' from profiles p where p.id = u),
    'orders', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'status', o.status, 'locked_price_minor', o.locked_price_minor, 'currency', o.currency, 'created_at', o.created_at) order by o.created_at) from orders o where o.customer_id = u or o.vendor_id = u), '[]'::jsonb),
    'reviews_written', coalesce((select jsonb_agg(jsonb_build_object('id', r.id, 'rating', r.rating, 'body', r.body, 'created_at', r.created_at) order by r.created_at) from reviews r where r.customer_id = u), '[]'::jsonb),
    'messages_sent', coalesce((select jsonb_agg(jsonb_build_object('id', m.id, 'body', m.body, 'created_at', m.created_at) order by m.created_at) from messages m where m.sender_id = u), '[]'::jsonb),
    'feedback', coalesce((select jsonb_agg(jsonb_build_object('kind', f.kind, 'message', f.message, 'created_at', f.created_at) order by f.created_at) from feedback_messages f where f.user_id = u), '[]'::jsonb),
    'blocked_people', (select count(*) from user_blocks where blocker_id = u),
    'consents', (select to_jsonb(c) - 'user_id' from user_consents c where c.user_id = u),
    'coins', coalesce((select sum(amount) from token_ledger where user_id = u and status = 'granted'), 0),
    'xp', coalesce((select xp from user_xp where user_id = u), 0),
    'saved_places', coalesce((select jsonb_agg(jsonb_build_object('kind', s.kind, 'label', s.label, 'address', s.address, 'note', s.note, 'lat', s.lat, 'lng', s.lng) order by s.created_at) from saved_places s where s.user_id = u), '[]'::jsonb),
    'emergency_contacts', coalesce((select jsonb_agg(jsonb_build_object('name', e.name, 'phone', e.phone) order by e.created_at) from emergency_contacts e where e.user_id = u), '[]'::jsonb),
    'sos_alerts', coalesce((select jsonb_agg(jsonb_build_object('created_at', a.created_at, 'status', a.status) order by a.created_at) from sos_alerts a where a.user_id = u), '[]'::jsonb)
  );
end $$;
''')

p.create('supabase/migrations/0112_delivery_and_options.sql', '''-- Delivery fee, Minimum order and Options (MASTER_PLAN "Vendors of every kind"; design approved by the user 2026-12-30).
-- Delivery fee: Fixed fee, or By distance (a starting price plus a price for each km). Optional: Free delivery over, Delivery distance limit, Minimum order.
-- The vendor sets it; the franchise may set it for one vendor or all, and may switch off "Vendor may change delivery fee"; the Master can always override.
-- The server works the fee out. It is part of the locked price and is also kept on its own line (orders.delivery_fee_minor). Coupons do not lower it.
-- Pickup and "Vendor comes to me" have no delivery fee and no Minimum order.
-- By distance: the straight line from the shop to the customer; every km that is started counts as a whole km.
-- Options: groups of choices on an item (pick one, or pick several), each choice with its own extra price, priced on the server.

-- ===== Settings =====
create table shop_delivery (
  vendor_id uuid primary key references vendors(id) on delete cascade,
  currency char(3) not null,                                     -- the currency the amounts were typed in; another one than the shop's = must be typed again
  mode text not null default 'fixed' check (mode in ('fixed', 'distance')),
  fee_minor integer not null default 0 check (fee_minor between 0 and 100000000),              -- the Fixed fee, or the starting price
  per_km_minor integer not null default 0 check (per_km_minor between 0 and 100000000),
  free_over_minor integer check (free_over_minor between 1 and 1000000000),
  limit_m integer check (limit_m between 100 and 200000),
  min_order_minor integer not null default 0 check (min_order_minor between 0 and 1000000000),
  updated_at timestamptz not null default now()
);
-- What a franchise set for all its shops, one row per currency. New shops and shops that change to that currency take it over.
create table franchise_delivery (
  franchise_id uuid not null references franchises(id) on delete cascade,
  currency char(3) not null,
  mode text not null check (mode in ('fixed', 'distance')),
  fee_minor integer not null, per_km_minor integer not null, free_over_minor integer, limit_m integer, min_order_minor integer not null,
  updated_at timestamptz not null default now(),
  primary key (franchise_id, currency)
);
alter table franchises add column vendors_may_change_delivery boolean not null default true;
alter table shop_delivery enable row level security;
alter table franchise_delivery enable row level security;
create policy shop_delivery_read on shop_delivery for select to authenticated
  using (vendor_id = auth.uid() or app.is_master() or exists (select 1 from vendors v where v.id = vendor_id and app.is_staff_of(v.franchise_id)));
create policy franchise_delivery_read on franchise_delivery for select to authenticated using (app.is_master() or app.is_staff_of(franchise_id));
grant select on shop_delivery, franchise_delivery to authenticated;
revoke insert, update, delete on shop_delivery, franchise_delivery from anon, authenticated;

create function app.amount_of(p jsonb, k text) returns integer language plpgsql immutable set search_path = public as $$
begin
  if coalesce(p->>k, '') = '' then return null; end if;
  if (p->>k) !~ '^[0-9]{1,9}$' then raise exception 'invalid delivery amount'; end if;
  return (p->>k)::integer;
end $$;

-- p: mode, feeMinor, perKmMinor, freeOverMinor, limitM, minOrderMinor, currency (the one the amounts were typed in).
create function app.write_delivery(v vendors, p jsonb) returns void language plpgsql security definer set search_path = public as $$
begin
  if coalesce(p->>'mode', '') not in ('fixed', 'distance') then raise exception 'choose Fixed fee or By distance'; end if;
  if coalesce(p->>'currency', '') <> v.currency then raise exception 'enter the price in the shop currency'; end if;
  if p->>'mode' = 'distance' and (v.lat is null or v.lng is null) then raise exception 'set the shop location first'; end if;
  insert into shop_delivery (vendor_id, currency, mode, fee_minor, per_km_minor, free_over_minor, limit_m, min_order_minor)
  values (v.id, v.currency, p->>'mode', coalesce(app.amount_of(p, 'feeMinor'), 0), case when p->>'mode' = 'distance' then coalesce(app.amount_of(p, 'perKmMinor'), 0) else 0 end,
          nullif(app.amount_of(p, 'freeOverMinor'), 0), nullif(app.amount_of(p, 'limitM'), 0), coalesce(app.amount_of(p, 'minOrderMinor'), 0))
  on conflict (vendor_id) do update set currency = excluded.currency, mode = excluded.mode, fee_minor = excluded.fee_minor, per_km_minor = excluded.per_km_minor,
    free_over_minor = excluded.free_over_minor, limit_m = excluded.limit_m, min_order_minor = excluded.min_order_minor, updated_at = now();
end $$;
revoke all on function app.amount_of(jsonb, text), app.write_delivery(vendors, jsonb) from public, anon, authenticated;

create function public.set_shop_delivery(p_delivery jsonb, p_vendor uuid default null) returns void language plpgsql security definer set search_path = public as $$
declare v vendors%rowtype; lvl text; was jsonb;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into v from vendors where id = coalesce(p_vendor, auth.uid()) for update;
  lvl := case when v.id is not null then app.shop_level(v) end;
  if lvl is null then raise exception 'not allowed'; end if;
  if lvl = 'vendor' and not (select f.vendors_may_change_delivery from franchises f where f.id = v.franchise_id) then raise exception 'your franchise sets this'; end if;
  select to_jsonb(d) - 'vendor_id' - 'updated_at' into was from shop_delivery d where d.vendor_id = v.id;
  perform app.write_delivery(v, p_delivery);
  insert into shop_changes (franchise_id, vendor_id, changed_by, level, what, before, after)
  select v.franchise_id, v.id, auth.uid(), lvl, 'delivery', was, to_jsonb(d) - 'vendor_id' - 'updated_at' from shop_delivery d where d.vendor_id = v.id;
  if lvl <> 'vendor' then perform app.queue_message(v.id, 'shop.delivery_changed'); end if;
end $$;

-- One Delivery fee for every shop of the franchise that uses this currency (and for its new shops). Returns how many shops were changed.
create function public.set_franchise_delivery(p_franchise uuid, p_delivery jsonb) returns integer language plpgsql security definer set search_path = public as $$
declare v vendors%rowtype; n integer := 0; cur text := coalesce(p_delivery->>'currency', '');
begin
  if not (app.is_master() or app.is_staff_of(p_franchise)) then raise exception 'not allowed'; end if;
  if not app.currency_offered(p_franchise, cur) then raise exception 'this currency is not offered here'; end if;
  if coalesce(p_delivery->>'mode', '') not in ('fixed', 'distance') then raise exception 'choose Fixed fee or By distance'; end if;
  insert into franchise_delivery (franchise_id, currency, mode, fee_minor, per_km_minor, free_over_minor, limit_m, min_order_minor)
  values (p_franchise, cur, p_delivery->>'mode', coalesce(app.amount_of(p_delivery, 'feeMinor'), 0), case when p_delivery->>'mode' = 'distance' then coalesce(app.amount_of(p_delivery, 'perKmMinor'), 0) else 0 end,
          nullif(app.amount_of(p_delivery, 'freeOverMinor'), 0), nullif(app.amount_of(p_delivery, 'limitM'), 0), coalesce(app.amount_of(p_delivery, 'minOrderMinor'), 0))
  on conflict (franchise_id, currency) do update set mode = excluded.mode, fee_minor = excluded.fee_minor, per_km_minor = excluded.per_km_minor,
    free_over_minor = excluded.free_over_minor, limit_m = excluded.limit_m, min_order_minor = excluded.min_order_minor, updated_at = now();
  for v in select * from vendors where franchise_id = p_franchise and currency = cur and (p_delivery->>'mode' = 'fixed' or lat is not null) loop
    perform public.set_shop_delivery(p_delivery, v.id);
    n := n + 1;
  end loop;
  return n;
end $$;

create function public.set_vendors_may_change_delivery(p_franchise uuid, p_may boolean) returns void language plpgsql security definer set search_path = public as $$
begin
  if not (app.is_master() or app.is_staff_of(p_franchise)) then raise exception 'not allowed'; end if;
  update franchises set vendors_may_change_delivery = coalesce(p_may, true) where id = p_franchise;
  if not found then raise exception 'franchise not found'; end if;
end $$;

create function public.my_shop_delivery() returns jsonb language sql stable security definer set search_path = public as $$
  select jsonb_build_object('currency', v.currency, 'may_change', f.vendors_may_change_delivery, 'has_location', v.lat is not null and v.lng is not null,
    'delivery', (select to_jsonb(d) - 'vendor_id' - 'updated_at' from shop_delivery d where d.vendor_id = v.id))
  from vendors v join franchises f on f.id = v.franchise_id where v.id = auth.uid()
$$;
revoke all on function public.set_shop_delivery(jsonb, uuid), public.set_franchise_delivery(uuid, jsonb), public.set_vendors_may_change_delivery(uuid, boolean), public.my_shop_delivery() from public, anon;
grant execute on function public.set_shop_delivery(jsonb, uuid), public.set_franchise_delivery(uuid, jsonb), public.set_vendors_may_change_delivery(uuid, boolean), public.my_shop_delivery() to authenticated;

-- A new shop, or one that changed its currency or franchise, takes what the franchise set for that currency. Without that, a new shop delivers for free
-- until the vendor sets a fee, and a shop whose currency changed offers no delivery until the fee is typed again.
create function app.shop_delivery_default() returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into shop_delivery (vendor_id, currency, mode, fee_minor, per_km_minor, free_over_minor, limit_m, min_order_minor)
  select new.id, d.currency, d.mode, d.fee_minor, d.per_km_minor, d.free_over_minor, d.limit_m, d.min_order_minor
  from franchise_delivery d where d.franchise_id = new.franchise_id and d.currency = new.currency
  on conflict (vendor_id) do update set currency = excluded.currency, mode = excluded.mode, fee_minor = excluded.fee_minor, per_km_minor = excluded.per_km_minor,
    free_over_minor = excluded.free_over_minor, limit_m = excluded.limit_m, min_order_minor = excluded.min_order_minor, updated_at = now();
  return new;
end $$;
revoke all on function app.shop_delivery_default() from public, anon, authenticated;
create trigger vendors_zz_delivery_new after insert on vendors for each row execute function app.shop_delivery_default();
create trigger vendors_zz_delivery_changed after update on vendors for each row when (old.currency is distinct from new.currency or old.franchise_id is distinct from new.franchise_id) execute function app.shop_delivery_default();

insert into message_templates (key, title_en, body_en) values
  ('shop.delivery_changed', 'Your delivery fee was changed', 'Your franchise changed it. Open Delivery fee to see it.');
insert into message_template_texts (key, language_code, title, body, source) values
  ('shop.delivery_changed', 'th', 'ค่าจัดส่งของคุณถูกเปลี่ยน', 'แฟรนไชส์ของคุณเป็นผู้เปลี่ยน เปิดหน้าค่าจัดส่งเพื่อดู', 'typed');

-- ===== The fee for one order =====
-- p_total: the items before any coupon. status: ok, share_location (By distance or a limit, and the place is unknown), too_far, below_minimum, unavailable.
create function app.delivery_quote(v vendors, p_total bigint, p_lat double precision, p_lng double precision) returns jsonb language plpgsql stable security definer set search_path = public as $$
declare d shop_delivery%rowtype; far double precision; fee bigint; st text := 'ok';
begin
  select * into d from shop_delivery where vendor_id = v.id;
  if d.vendor_id is null then return jsonb_build_object('status', 'ok', 'currency', v.currency, 'fee_minor', 0, 'min_order_minor', 0); end if;
  if d.currency <> v.currency or (d.mode = 'distance' and v.lat is null) then return jsonb_build_object('status', 'unavailable', 'currency', v.currency); end if;
  if p_lat is not null and p_lng is not null and v.lat is not null then far := app.distance_m(v.lat, v.lng, p_lat, p_lng); end if;
  if d.mode = 'fixed' then fee := d.fee_minor;
  elsif far is not null then fee := d.fee_minor + d.per_km_minor::bigint * ceil(far / 1000)::bigint;
  end if;
  if d.free_over_minor is not null and p_total >= d.free_over_minor then fee := 0; end if;
  if far is null and (fee is null or (d.limit_m is not null and v.lat is not null)) then st := 'share_location';
  elsif d.limit_m is not null and far > d.limit_m then st := 'too_far';
  elsif p_total < d.min_order_minor then st := 'below_minimum';
  end if;
  return jsonb_build_object('status', st, 'currency', v.currency, 'mode', d.mode, 'fee_minor', fee, 'base_minor', d.fee_minor, 'per_km_minor', d.per_km_minor,
    'free_over_minor', d.free_over_minor, 'limit_m', d.limit_m, 'min_order_minor', d.min_order_minor, 'distance_m', round(far));
end $$;
revoke all on function app.delivery_quote(vendors, bigint, double precision, double precision) from public, anon, authenticated;

create function public.delivery_quote(p_vendor uuid, p_total bigint, p_lat double precision default null, p_lng double precision default null) returns jsonb language plpgsql stable security definer set search_path = public as $$
declare v vendors%rowtype;
begin
  select * into v from vendors where id = p_vendor and approved and published;
  if v.id is null then raise exception 'this provider is not available'; end if;
  return app.delivery_quote(v, greatest(coalesce(p_total, 0), 0), p_lat, p_lng);
end $$;
revoke all on function public.delivery_quote(uuid, bigint, double precision, double precision) from public;
grant execute on function public.delivery_quote(uuid, bigint, double precision, double precision) to anon, authenticated;

alter table orders add column delivery_fee_minor integer not null default 0 check (delivery_fee_minor >= 0);  -- already inside locked_price_minor
-- Same as 0111, plus: the delivery fee is as locked as the price.
create or replace function app.enforce_order_rules() returns trigger language plpgsql set search_path = public as $$
declare
  caller uuid := auth.uid();
  internal boolean := coalesce(current_setting('app.order_internal', true), '') = '1';
begin
  if caller is not null and not app.is_master() and not internal then
    if new.customer_id is distinct from old.customer_id or new.vendor_id is distinct from old.vendor_id
       or new.franchise_id is distinct from old.franchise_id or new.booked_start is distinct from old.booked_start
       or new.booked_end is distinct from old.booked_end or new.payment_method is distinct from old.payment_method
       or new.rounded_lat is distinct from old.rounded_lat or new.rounded_lng is distinct from old.rounded_lng
       or new.created_at is distinct from old.created_at
       or new.cancelled_at is distinct from old.cancelled_at or new.cancelled_by is distinct from old.cancelled_by
       or new.cancel_reason is distinct from old.cancel_reason or new.reschedule_count is distinct from old.reschedule_count
       or new.completion_confirmed_at is distinct from old.completion_confirmed_at or new.completion_method is distinct from old.completion_method
       or new.vendor_paid_at is distinct from old.vendor_paid_at or new.customer_paid_confirmed_at is distinct from old.customer_paid_confirmed_at
       or new.fulfilment is distinct from old.fulfilment or new.coupon_code is distinct from old.coupon_code or new.discount_minor is distinct from old.discount_minor then
      raise exception 'order details are fixed; cancel and place a new order';
    end if;
  end if;
  if new.approved_extras_minor is distinct from old.approved_extras_minor and pg_trigger_depth() < 2 then
    raise exception 'extras change only through customer approval';
  end if;
  if caller is not null and caller = old.customer_id and caller <> old.vendor_id and not app.is_master() and not internal then
    if new.status is distinct from old.status and new.status <> 'cancelled' then
      raise exception 'customers may only cancel an order';
    end if;
    if new.proof_photo_count is distinct from old.proof_photo_count then
      raise exception 'customers cannot change proof photos';
    end if;
  end if;
  if new.status is distinct from old.status then
    if not (
      (old.status = 'requested'  and new.status in ('accepted','cancelled')) or
      (old.status = 'accepted'   and new.status in ('on_the_way','started','cancelled')) or
      (old.status = 'on_the_way' and new.status in ('arrived','cancelled')) or
      (old.status = 'arrived'    and new.status in ('started','cancelled')) or
      (old.status = 'started'    and new.status in ('done','cancelled'))
    ) then
      raise exception 'illegal order transition % -> %', old.status, new.status;
    end if;
    if new.status = 'done' and new.proof_photo_count < 1 then
      raise exception 'proof photo required to mark done';
    end if;
    if new.status = 'cancelled' then
      new.cancelled_at := now();
      if not internal then
        new.cancelled_by := caller;
        new.cancel_reason := case when caller = old.vendor_id then 'vendor' when caller = old.customer_id then 'customer' else 'staff' end;
      end if;
    end if;
  end if;
  if new.locked_price_minor is distinct from old.locked_price_minor or new.currency is distinct from old.currency or new.delivery_fee_minor is distinct from old.delivery_fee_minor then
    raise exception 'price is locked';
  end if;
  return new;
end $$;

-- ===== Options =====
create table offer_option_groups (
  id uuid primary key default gen_random_uuid(),
  offer_id uuid not null references offers(id) on delete cascade,
  title text not null check (char_length(title) between 1 and 60),
  pick text not null check (pick in ('one', 'several')),   -- one: the customer must pick exactly one; several: none, one or more
  sort integer not null default 0
);
create index offer_option_groups_offer_idx on offer_option_groups (offer_id);
create table offer_option_choices (
  id uuid primary key default gen_random_uuid(),
  group_id uuid not null references offer_option_groups(id) on delete cascade,
  title text not null check (char_length(title) between 1 and 60),
  extra_minor integer not null default 0 check (extra_minor between 0 and 100000000),  -- in the currency of the item
  available boolean not null default true,
  sort integer not null default 0
);
create index offer_option_choices_group_idx on offer_option_choices (group_id);
alter table offer_option_groups enable row level security;
alter table offer_option_choices enable row level security;
-- Whoever can see the item can see its options.
create policy option_groups_read on offer_option_groups for select to anon, authenticated using (exists (select 1 from offers o where o.id = offer_id));
create policy option_choices_read on offer_option_choices for select to anon, authenticated using (exists (select 1 from offer_option_groups g where g.id = group_id));
grant select on offer_option_groups, offer_option_choices to anon, authenticated;
revoke insert, update, delete on offer_option_groups, offer_option_choices from anon, authenticated;
alter table order_items add column choices jsonb not null default '[]'::jsonb;  -- what was picked, as it was that day: [{"title": "Large", "extra_minor": 2000}]

-- Replaces the options of an item. p: [{"title", "pick", "choices": [{"title", "extraMinor", "available"}]}]
create function app.write_options(p_offer uuid, p jsonb) returns void language plpgsql security definer set search_path = public as $$
declare g jsonb; c jsonb; gid uuid; gi integer := 0; ci integer;
begin
  if jsonb_typeof(p) <> 'array' or jsonb_array_length(p) > 10 then raise exception 'at most 10 option groups'; end if;
  delete from offer_option_groups where offer_id = p_offer;
  for g in select * from jsonb_array_elements(p) loop
    if char_length(btrim(coalesce(g->>'title', ''))) not between 1 and 60 then raise exception 'every option group needs a name'; end if;
    if coalesce(g->>'pick', '') not in ('one', 'several') then raise exception 'choose Pick one or Pick several'; end if;
    if jsonb_typeof(g->'choices') is distinct from 'array' or jsonb_array_length(g->'choices') not between 1 and 30 then raise exception 'an option group needs 1 to 30 choices'; end if;
    insert into offer_option_groups (offer_id, title, pick, sort) values (p_offer, btrim(g->>'title'), g->>'pick', gi) returning id into gid;
    gi := gi + 1; ci := 0;
    for c in select * from jsonb_array_elements(g->'choices') loop
      if char_length(btrim(coalesce(c->>'title', ''))) not between 1 and 60 then raise exception 'every choice needs a name'; end if;
      if coalesce(c->>'extraMinor', '0') !~ '^[0-9]{1,8}$' then raise exception 'invalid price'; end if;
      insert into offer_option_choices (group_id, title, extra_minor, available, sort) values (gid, btrim(c->>'title'), coalesce(c->>'extraMinor', '0')::integer, coalesce((c->>'available')::boolean, true), ci);
      ci := ci + 1;
    end loop;
    if g->>'pick' = 'one' and not exists (select 1 from offer_option_choices where group_id = gid and available) then raise exception 'a Pick one group needs a choice that is available'; end if;
  end loop;
end $$;
revoke all on function app.write_options(uuid, jsonb) from public, anon, authenticated;

-- Checks what a customer picked for one item and returns it with its prices. Every "one" group must have exactly one choice.
create function app.read_choices(p_offer uuid, p_choices jsonb) returns jsonb language plpgsql stable security definer set search_path = public as $$
declare ids uuid[]; r jsonb;
begin
  if p_choices is null or jsonb_typeof(p_choices) = 'null' then p_choices := '[]'::jsonb; end if;
  if jsonb_typeof(p_choices) <> 'array' or jsonb_array_length(p_choices) > 100 then raise exception 'these options cannot be ordered'; end if;
  select coalesce(array_agg(x::uuid), '{}') into ids from jsonb_array_elements_text(p_choices) x;
  select coalesce(jsonb_agg(jsonb_build_object('title', c.title, 'extra_minor', c.extra_minor) order by g.sort, c.sort), '[]'::jsonb) into r
  from offer_option_choices c join offer_option_groups g on g.id = c.group_id where g.offer_id = p_offer and c.available and c.id = any(ids);
  if jsonb_array_length(r) <> cardinality(ids) then raise exception 'these options cannot be ordered'; end if;  -- unknown, of another item, sold out or twice
  if exists (select 1 from offer_option_groups g where g.offer_id = p_offer and g.pick = 'one' and (select count(*) from offer_option_choices c where c.group_id = g.id and c.id = any(ids)) <> 1) then
    raise exception 'pick one of each option';
  end if;
  return r;
end $$;
revoke all on function app.read_choices(uuid, jsonb) from public, anon, authenticated;

-- Same as 0111, plus the options of the item.
create or replace function app.write_offer(v vendors, o jsonb) returns uuid language plpgsql security definer set search_path = public as $$
declare
  oid uuid := nullif(o->>'id', '')::uuid;
  old offers%rowtype;
  kind text;
  cur text := nullif(o->>'currency', '');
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
  -- The app says which currency the price was typed in. After a change of the shop currency an old price must be typed again, never reused.
  if coalesce(cur, old.currency, v.currency) <> v.currency then raise exception 'enter the price in the shop currency'; end if;
  if not (o ? 'options') and old.id is not null and old.currency <> v.currency and exists (
    select 1 from offer_option_choices c join offer_option_groups g on g.id = c.group_id where g.offer_id = old.id and c.extra_minor > 0) then
    raise exception 'enter the price in the shop currency';  -- the extra prices of its options are in the old currency too
  end if;
  kind := coalesce(nullif(o->>'type', ''), old.type::text, 'service');
  if kind not in ('service', 'product') then raise exception 'unknown item type'; end if;
  dur := case when kind = 'product' then null else nullif(o->>'durationMinutes', '')::integer end;

  if oid is not null then
    update offers set type = kind::app.offer_type, title = btrim(o->>'title'), price_minor = (o->>'priceMinor')::integer,
      discount_price_minor = disc, discount_ends_on = disc_end,
      price_is_from = coalesce((o->>'priceIsFrom')::boolean, false), duration_minutes = dur,
      service_location = (o->>'serviceLocation')::app.service_location, payment_methods = pays,
      active = coalesce((o->>'active')::boolean, true), category_id = v.category_id, currency = v.currency,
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
  if o ? 'options' then perform app.write_options(oid, o->'options'); end if;  -- not sent = unchanged
  return oid;
end $$;

-- Same as 0110, plus the delivery fee, the minimum order and the options.
drop function public.place_order(uuid, jsonb, timestamptz, app.payment_method, double precision, double precision, app.fulfilment, text);
create function public.place_order(
  p_vendor uuid, p_items jsonb, p_start timestamptz, p_payment app.payment_method,
  p_lat double precision default null, p_lng double precision default null,
  p_fulfilment app.fulfilment default 'at_my_place', p_coupon text default null,
  p_delivery_fee integer default null  -- the fee the customer saw; the order is refused when it is no longer that
) returns uuid language plpgsql security definer set search_path = public as $$
declare
  caller uuid := auth.uid();
  me profiles%rowtype; v vendors%rowtype; fr franchises%rowtype; off offers%rowtype; cp vendor_coupons%rowtype;
  item jsonb; qty integer; total integer := 0; minutes integer := 0; discount integer := 0;
  picked jsonb; extras integer; quote jsonb; fee integer := 0;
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
    picked := app.read_choices(off.id, item->'choices');
    select coalesce(sum((x->>'extra_minor')::integer), 0) into extras from jsonb_array_elements(picked) x;
    total := total + (app.effective_price(off) + extras) * qty;
    -- Only services use the vendor's time; a product has no duration.
    if off.type <> 'product' then minutes := minutes + coalesce(off.duration_minutes, 60) * qty; end if;
  end loop;

  -- Free delivery over and Minimum order look at the items before a coupon, and a coupon never lowers the fee.
  if p_fulfilment = 'delivery' then
    quote := app.delivery_quote(v, total, p_lat, p_lng);
    case quote->>'status'
      when 'ok' then fee := (quote->>'fee_minor')::integer;
      when 'share_location' then raise exception 'share your location for the delivery fee';
      when 'too_far' then raise exception 'you are outside the delivery distance of this shop';
      when 'below_minimum' then raise exception 'the minimum order for delivery is not reached';
      else raise exception 'delivery is not available at this shop';
    end case;
  end if;
  if fee <> coalesce(p_delivery_fee, 0) then raise exception 'the delivery fee changed'; end if;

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

  insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, payment_method, booked_start, booked_end, rounded_lat, rounded_lng, fulfilment, coupon_code, discount_minor, delivery_fee_minor)
  values (v.franchise_id, caller, p_vendor, total - discount + fee, p_payment, p_start, ends,
          case when p_lat is null then null else round(p_lat::numeric, 2)::double precision end,
          case when p_lng is null then null else round(p_lng::numeric, 2)::double precision end,
          p_fulfilment, case when discount > 0 or cp.id is not null then cp.code end, discount, fee)
  returning id into new_id;

  for item in select * from jsonb_array_elements(p_items) loop
    select * into off from offers where id = (item->>'offer_id')::uuid and vendor_id = p_vendor and active;
    picked := app.read_choices(off.id, item->'choices');
    select coalesce(sum((x->>'extra_minor')::integer), 0) into extras from jsonb_array_elements(picked) x;
    insert into order_items (order_id, franchise_id, offer_id, title, price_minor, normal_price_minor, quantity, choices)
    values (new_id, v.franchise_id, off.id, off.title, app.effective_price(off) + extras, off.price_minor + extras, (item->>'quantity')::integer, picked);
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
revoke all on function public.place_order(uuid, jsonb, timestamptz, app.payment_method, double precision, double precision, app.fulfilment, text, integer) from public, anon;
grant execute on function public.place_order(uuid, jsonb, timestamptz, app.payment_method, double precision, double precision, app.fulfilment, text, integer) to authenticated;

-- Same as 0111, plus the delivery settings and the options.
create or replace function public.public_shop(p_vendor uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare v vendors%rowtype; r jsonb; hide boolean;
begin
  select * into v from vendors where id = p_vendor and approved and published;
  if v.id is null then return null; end if;
  select coalesce(c.privacy_level = 'private', false) into hide from categories c where c.id = v.category_id;
  select jsonb_build_object(
    'id', v.id, 'shop_name', v.shop_name, 'description', case when hide then null else v.description end, 'address', case when hide then null else v.address end,
    'comes_to_you', v.comes_to_you, 'verified', v.verified, 'founding', v.founding_at is not null, 'theme_color', public.shop_theme(v.id), 'currency', v.currency,
    'online', v.online, 'schedule', v.schedule, 'profile_photo_path', v.profile_photo_path, 'logo_path', v.logo_path, 'banner_path', v.banner_path,
    'delivery', (select jsonb_build_object('mode', d.mode, 'fee_minor', d.fee_minor, 'per_km_minor', d.per_km_minor, 'free_over_minor', d.free_over_minor, 'limit_m', d.limit_m, 'min_order_minor', d.min_order_minor)
                 from shop_delivery d where d.vendor_id = v.id and d.currency = v.currency),
    'rating', (select jsonb_build_object('average', s.rating_average, 'count', s.review_count) from vendor_rating_stats s where s.vendor_id = v.id),
    'sections', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'title', s.title) order by s.sort, s.created_at) from shop_sections s where s.vendor_id = v.id), '[]'::jsonb),
    'offers', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'type', o.type, 'title', o.title, 'price_minor', o.price_minor, 'section_id', o.section_id,
                'discount_price_minor', case when app.discount_live(o) then o.discount_price_minor end,
                'discount_ends_on', case when app.discount_live(o) then o.discount_ends_on end,
                'discount_percent', case when app.discount_live(o) and o.price_minor > 0 then round((o.price_minor - o.discount_price_minor) * 100.0 / o.price_minor)::integer end,
                'options', coalesce((select jsonb_agg(jsonb_build_object('title', g.title, 'pick', g.pick,
                    'choices', (select coalesce(jsonb_agg(jsonb_build_object('title', c.title, 'extra_minor', c.extra_minor) order by c.sort), '[]'::jsonb) from offer_option_choices c where c.group_id = g.id and c.available)) order by g.sort)
                  from offer_option_groups g where g.offer_id = o.id), '[]'::jsonb),
                'sold_out', (not o.available) or (o.stock is not null and o.stock = 0)) order by o.title) from offers o where o.vendor_id = v.id and o.active), '[]'::jsonb)
  ) into r;
  return r;
end $$;
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''  localMidnightMs, fulfilLabel, fulfilments, isUuid, sortBySection, type Fulfilment, type OfferFront, type SectionView, type TimeRange,
  customerAppShopUrl, pickDisclaimer, readableOn, noFavouriteAlerts, type FavouriteAlerts, type ShopPublicInfo,
''',
'''  localMidnightMs, fulfilLabel, fulfilments, isUuid, sortBySection, type Fulfilment, type OfferFront, type SectionView, type TimeRange,
  choiceTitles, deliveryProblem, extrasMinor, quantityOf, withQuantity, type CartLine, type DeliveryQuote,
  customerAppShopUrl, pickDisclaimer, readableOn, noFavouriteAlerts, type FavouriteAlerts, type ShopPublicInfo,
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''import { useSearchCenter } from '../../src/state/useSearchCenter';
import { VendorReviews } from '../../src/components/VendorReviews';
''',
'''import { useSearchCenter } from '../../src/state/useSearchCenter';
import { OptionsSheet } from '../../src/components/OptionsSheet';
import { VendorReviews } from '../../src/components/VendorReviews';
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''  const [loadError, setLoadError] = useState<string | null>(null);
  const [qty, setQty] = useState<Record<string, number>>({});
  const [scheduled, setScheduled] = useState(true);
''',
'''  const [loadError, setLoadError] = useState<string | null>(null);
  const [cart, setCart] = useState<CartLine[]>([]);
  const [optionsFor, setOptionsFor] = useState<OfferFront | null>(null);
  const [quote, setQuote] = useState<DeliveryQuote | null>(null);
  const [scheduled, setScheduled] = useState(true);
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''  const shown = useMemo(() => sortBySection(offers ?? [], sections), [offers, sections]);
  const chosen = (offers ?? []).filter((o) => (qty[o.id] ?? 0) > 0);
  const durationMinutes = bookingDurationMinutes(chosen.map((o) => ({ type: o.type, durationMinutes: o.durationMinutes, quantity: qty[o.id] ?? 0 })));
  const total = chosen.reduce((sum, o) => sum + o.payMinor * (qty[o.id] ?? 0), 0);
  const day = days[dayIndex];
''',
'''  const shown = useMemo(() => sortBySection(offers ?? [], sections), [offers, sections]);
  const chosen = cart.flatMap((line) => { const offer = (offers ?? []).find((o) => o.id === line.offerId); return offer ? [{ line, offer }] : []; });
  const currency = chosen[0]?.offer.currency ?? offers?.[0]?.currency ?? null; // one currency per shop
  const durationMinutes = bookingDurationMinutes(chosen.map(({ line, offer }) => ({ type: offer.type, durationMinutes: offer.durationMinutes, quantity: line.quantity })));
  const itemsTotal = chosen.reduce((sum, { line, offer }) => sum + (offer.payMinor + extrasMinor(offer.options, line.choiceIds)) * line.quantity, 0);
  const day = days[dayIndex];
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''  const way = ways.includes(fulfilment) ? fulfilment : 'delivery';
  const priceLine = (o: OfferFront) => (o.type === 'product' ? formatMoney(o.payMinor) : t('c.place.priceDuration', { price: formatMoney(o.payMinor), minutes: o.durationMinutes ?? DEFAULT_DURATION_MINUTES }));

  const setQuantity = (id: string, next: number) => { setQty((q) => ({ ...q, [id]: Math.max(0, Math.min(99, next)) })); setStartMs(null); };
  const canPlace = live && chosen.length > 0 && (!booked || startStillValid) && !placing;

''',
'''  const way = ways.includes(fulfilment) ? fulfilment : 'delivery';
  // The server works the delivery fee out; it is asked again whenever the items, the way or the shared place change.
  const delivering = way === 'delivery' && chosen.length > 0;
  const sharedPlace = shareLocation && source === 'gps' ? center : null;
  const placeLat = sharedPlace?.lat ?? null; const placeLng = sharedPlace?.lng ?? null;
  useEffect(() => {
    setQuote(null);
    if (!apis || !isUuid(vendorId) || !delivering) return undefined;
    let alive = true;
    void apis.delivery.quote(vendorId, itemsTotal, placeLat !== null && placeLng !== null ? { lat: placeLat, lng: placeLng } : null).then((r) => { if (!alive) return; if (r.ok) setQuote(r.data); else setError(r.message); });
    return () => { alive = false; };
  }, [apis, vendorId, delivering, itemsTotal, placeLat, placeLng]);
  const noDelivery = delivering && quote ? deliveryProblem(quote) : null;
  const feeMinor = delivering && quote?.status === 'ok' ? quote.feeMinor ?? 0 : 0;
  const total = itemsTotal + feeMinor;
  const priceLine = (o: OfferFront) => (o.type === 'product' ? formatMoney(o.payMinor, o.currency) : t('c.place.priceDuration', { price: formatMoney(o.payMinor, o.currency), minutes: o.durationMinutes ?? DEFAULT_DURATION_MINUTES }));

  const setQuantity = (id: string, next: number, choiceIds: readonly string[] = []) => { setCart((c) => withQuantity(c, id, choiceIds, next)); setStartMs(null); };
  const canPlace = live && chosen.length > 0 && (!booked || startStillValid) && (!delivering || quote?.status === 'ok') && !placing;

''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''      vendorId,
      items: chosen.map((o) => ({ offerId: o.id, quantity: qty[o.id] ?? 1 })),
      startMs: booked ? startMs : null,
''',
'''      vendorId,
      items: cart.map((l) => ({ offerId: l.offerId, quantity: l.quantity, choiceIds: [...l.choiceIds] })),
      deliveryFeeMinor: feeMinor,
      startMs: booked ? startMs : null,
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''      coupon: coupon.trim() === '' ? null : coupon.trim(),
      location: shareLocation && source === 'gps' ? center : null,
    });
''',
'''      coupon: coupon.trim() === '' ? null : coupon.trim(),
      location: sharedPlace,
    });
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''
  const heading = (t: string) => <Text style={{ ...nativeText.h2, marginTop: spacing.md }}>{t}</Text>;
''',
'''
  /** Fewer, how many, more: for an item, or for an item with one set of choices. */
  const stepper = (o: OfferFront, choiceIds: readonly string[]) => {
    const n = quantityOf(cart, o.id, choiceIds);
    return (
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
        <View style={{ width: spacing.xxl * 2 }}><Button label="−" variant="secondary" onPress={() => setQuantity(o.id, n - 1, choiceIds)} /></View>
        <Text accessibilityLabel={t('c.place.quantity', { n })} style={{ ...nativeText.h2, minWidth: spacing.xl, textAlign: 'center' }}>{n}</Text>
        <View style={{ width: spacing.xxl * 2 }}><Button label="+" variant="secondary" disabled={o.soldOut} onPress={() => setQuantity(o.id, n + 1, choiceIds)} /></View>
      </View>
    );
  };
  const heading = (t: string) => <Text style={{ ...nativeText.h2, marginTop: spacing.md }}>{t}</Text>;
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''            {popularCards.map((o) => (
              <PictureCard key={o.id} uri={o.photoPath ? apis.shopFront.imageUrl(o.photoPath) : null} title={o.title} line={priceLine(o)} tag={t('shop.mostPopular')} onPress={o.soldOut ? undefined : () => setQuantity(o.id, (qty[o.id] ?? 0) + 1)} />
            ))}
''',
'''            {popularCards.map((o) => (
              <PictureCard key={o.id} uri={o.photoPath ? apis.shopFront.imageUrl(o.photoPath) : null} title={o.title} line={priceLine(o)} tag={t('shop.mostPopular')} onPress={o.soldOut ? undefined : () => { if (o.options.length > 0) setOptionsFor(o); else setQuantity(o.id, quantityOf(cart, o.id) + 1); }} />
            ))}
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''                <Text style={{ ...nativeText.bodyMuted }}>{priceLine(o)}</Text>
                {o.payMinor < o.priceMinor ? <PriceTag normal={formatMoney(o.priceMinor)} percent={o.discountPercent} /> : null}
                <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
                  <View style={{ width: spacing.xxl * 2 }}><Button label="−" variant="secondary" onPress={() => setQuantity(o.id, (qty[o.id] ?? 0) - 1)} /></View>
                  <Text accessibilityLabel={t('c.place.quantity', { n: qty[o.id] ?? 0 })} style={{ ...nativeText.h2, minWidth: spacing.xl, textAlign: 'center' }}>{qty[o.id] ?? 0}</Text>
                  <View style={{ width: spacing.xxl * 2 }}><Button label="+" variant="secondary" disabled={o.soldOut} onPress={() => setQuantity(o.id, (qty[o.id] ?? 0) + 1)} /></View>
                </View>
              </Card>
''',
'''                <Text style={{ ...nativeText.bodyMuted }}>{priceLine(o)}</Text>
                {o.payMinor < o.priceMinor ? <PriceTag normal={formatMoney(o.priceMinor, o.currency)} percent={o.discountPercent} /> : null}
                {o.options.length === 0 ? stepper(o, []) : (
                  <>
                    {cart.filter((l) => l.offerId === o.id).map((l) => (
                      <View key={l.key} style={{ gap: spacing.xs }}>
                        <Text style={{ ...nativeText.body }}>{choiceTitles(o.options, l.choiceIds)} · {formatMoney(o.payMinor + extrasMinor(o.options, l.choiceIds), o.currency)}</Text>
                        {stepper(o, l.choiceIds)}
                      </View>
                    ))}
                    <Button label={t('opt.choose')} variant="secondary" disabled={o.soldOut} onPress={() => setOptionsFor(o)} />
                  </>
                )}
              </Card>
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''          <Card>
            <Text style={{ ...nativeText.h1 }}>{t('order.total', { amount: formatMoney(total) })}</Text>
            <Text style={{ ...nativeText.caption }}>{t('c.place.priceLocked')}</Text>
''',
'''          <Card>
            {delivering && quote?.status === 'ok' ? <Text style={{ ...nativeText.body }}>{t('order.deliveryFee')} · {feeMinor === 0 ? t('dlv.fact.free') : formatMoney(feeMinor, quote.currency)}</Text> : null}
            {noDelivery ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{noDelivery}</Text> : null}
            <Text style={{ ...nativeText.h1 }}>{t('order.total', { amount: formatMoney(total, currency) })}</Text>
            <Text style={{ ...nativeText.caption }}>{t('c.place.priceLocked')}</Text>
''')

p.replace_once('apps/customer/app/order/[vendorId].tsx',
'''      <VendorReviews vendorId={vendorId} />
      <Modal visible={optionsOpen} transparent animationType="slide" onRequestClose={() => setOptionsOpen(false)}>
''',
'''      <VendorReviews vendorId={vendorId} />
      {optionsFor ? <OptionsSheet item={optionsFor} onClose={() => setOptionsFor(null)} onAdd={(ids) => { setQuantity(optionsFor.id, quantityOf(cart, optionsFor.id, ids) + 1, ids); setOptionsFor(null); }} /> : null}
      <Modal visible={optionsOpen} transparent animationType="slide" onRequestClose={() => setOptionsOpen(false)}>
''')

p.replace_once('apps/customer/app/request/[id].tsx',
'''          <TranslatedText style={{ ...nativeText.h2 }} text={o.shopName} />
          <Text style={{ ...nativeText.body }}>{t('c.req.offerLine', { price: formatMoney(o.priceMinor), minutes: o.etaMinutes })}{o.distanceM !== null ? t('c.req.away', { distance: formatDistance(o.distanceM) }) : ''}</Text>
          {open ? <Button label={busy ? t('c.req.choosing') : t('c.req.choose')} onPress={() => { void choose(o.id); }} disabled={busy} /> : null}
''',
'''          <TranslatedText style={{ ...nativeText.h2 }} text={o.shopName} />
          <Text style={{ ...nativeText.body }}>{t('c.req.offerLine', { price: formatMoney(o.priceMinor, o.currency), minutes: o.etaMinutes })}{o.distanceM !== null ? t('c.req.away', { distance: formatDistance(o.distanceM) }) : ''}</Text>
          {open ? <Button label={busy ? t('c.req.choosing') : t('c.req.choose')} onPress={() => { void choose(o.id); }} disabled={busy} /> : null}
''')

p.replace_once('apps/customer/src/components/VendorCard.tsx',
'''import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { formatDistance, formatMoney } from '@lelelolo/types';
import { Button, cardBoxStyle, TranslatedText } from '@lelelolo/ui';
''',
'''import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { activeCurrency, formatDistance, formatMoney } from '@lelelolo/types';
import { Button, cardBoxStyle, TranslatedText } from '@lelelolo/ui';
''')

p.replace_once('apps/customer/src/components/VendorCard.tsx',
'''
export const formatPrice = (minor: number | null): string => (minor === null ? translate('v.askPrice') : translate('v.fromPrice', { amount: formatMoney(minor) }));

''',
'''
/** The lowest price in the shop's own currency, with "about" the amount in the customer's currency when that is another one and the Master entered a rate. */
export const formatPrice = (v: Pick<SearchResult, 'minPriceMinor' | 'currency' | 'comparePriceMinor'>): string => {
  if (v.minPriceMinor === null) return translate('v.askPrice');
  const price = translate('v.fromPrice', { amount: formatMoney(v.minPriceMinor, v.currency) });
  const other = v.currency != null && v.currency !== activeCurrency() && v.comparePriceMinor != null;
  return other ? `${price} (${translate('v.about', { amount: formatMoney(v.comparePriceMinor ?? 0) })})` : price;
};

''')

p.replace_once('apps/customer/src/components/VendorCard.tsx',
'''          <Text style={{ ...nativeText.bodyMuted }}>
            {categoryName} · {formatDistance(vendor.distanceM)} · {rating === null ? translate('v.new') : `★ ${rating} (${vendor.reviewCount})`} · {formatPrice(vendor.minPriceMinor)}
          </Text>
''',
'''          <Text style={{ ...nativeText.bodyMuted }}>
            {categoryName} · {formatDistance(vendor.distanceM)} · {rating === null ? translate('v.new') : `★ ${rating} (${vendor.reviewCount})`} · {formatPrice(vendor)}
          </Text>
''')

p.replace_once('apps/customer/src/data/useCatalog.ts',
'''import { z } from 'zod';
import { BoostSchema, nameFrom, type TranslatedTexts } from '@lelelolo/types';
import { CategoryRowSchema, OfferPriceRowSchema, RankRowSchema, RatingRowSchema, VendorRowSchema, listingsFromRows, type VendorListing } from '@lelelolo/discovery';
''',
'''import { z } from 'zod';
import { activeCurrency, BoostSchema, ExchangeRateRowSchema, nameFrom, type TranslatedTexts } from '@lelelolo/types';
import { CategoryRowSchema, OfferPriceRowSchema, RankRowSchema, RatingRowSchema, VendorRowSchema, listingsFromRows, type VendorListing } from '@lelelolo/discovery';
''')

p.replace_once('apps/customer/src/data/useCatalog.ts',
'''    (async () => {
      const [v, o, c, r, b, k] = await Promise.all([
        client.from('vendors').select('id, shop_name, category_id, lat, lng, online, published, approved, verified, founding_at, schedule, profile_photo_path'),
        client.from('offers').select('vendor_id, price_minor, type').eq('active', true),
        client.from('categories').select('id, name, icon, icon_path').order('sort_order'),
''',
'''    (async () => {
      const [v, o, c, r, b, k, x] = await Promise.all([
        client.from('vendors').select('id, shop_name, category_id, lat, lng, online, published, approved, verified, founding_at, schedule, profile_photo_path'),
        client.from('offers').select('vendor_id, price_minor, currency, type').eq('active', true),
        client.from('categories').select('id, name, icon, icon_path').order('sort_order'),
''')

p.replace_once('apps/customer/src/data/useCatalog.ts',
'''        client.rpc('search_ranks'),
      ]);
''',
'''        client.rpc('search_ranks'),
        client.from('exchange_rates').select('currency, per_usd'),
      ]);
''')

p.replace_once('apps/customer/src/data/useCatalog.ts',
'''      const boost = !b.error && boostRow.success ? { percent: boostRow.data.percent, ids: boostRow.data.vendor_ids } : { percent: 0, ids: [] };
      setLive({ vendors: listingsFromRows(vendors.data, offers.data, !r.error && ratingRows.success ? ratingRows.data : [], boost, !k.error && rankRows.success ? rankRows.data : []), categories: cats.data.map((c) => ({ id: c.id, name: c.name, icon: c.icon ?? null, iconPath: c.icon_path ?? null })) });
    })().catch(() => { /* offline: the sample list stays */ });
''',
'''      const boost = !b.error && boostRow.success ? { percent: boostRow.data.percent, ids: boostRow.data.vendor_ids } : { percent: 0, ids: [] };
      // Exchange rates only compare shops with different currencies; without them such a shop is listed last under Lowest price.
      const rateRows = z.array(ExchangeRateRowSchema).safeParse(x.data);
      const rates = new Map(!x.error && rateRows.success ? rateRows.data.map((q) => [q.currency, q.per_usd] as const) : []);
      setLive({ vendors: listingsFromRows(vendors.data, offers.data, !r.error && ratingRows.success ? ratingRows.data : [], boost, !k.error && rankRows.success ? rankRows.data : [], { currency: activeCurrency(), rates }), categories: cats.data.map((c) => ({ id: c.id, name: c.name, icon: c.icon ?? null, iconPath: c.icon_path ?? null })) });
    })().catch(() => { /* offline: the sample list stays */ });
''')

p.replace_once('apps/customer/src/home/CustomerWidgets.tsx',
'''            <TranslatedText numberOfLines={2} style={{ ...nativeText.h3 }} text={c.title} />
            <PriceTag pay={formatMoney(c.payMinor)} normal={formatMoney(c.priceMinor)} percent={c.discountPercent} />
            <Text numberOfLines={1} style={{ ...nativeText.caption }}>{c.shopName}{c.distanceM !== null ? ` · ${formatDistance(c.distanceM)}` : ''}</Text>
''',
'''            <TranslatedText numberOfLines={2} style={{ ...nativeText.h3 }} text={c.title} />
            <PriceTag pay={formatMoney(c.payMinor, c.currency)} normal={formatMoney(c.priceMinor, c.currency)} percent={c.discountPercent} />
            <Text numberOfLines={1} style={{ ...nativeText.caption }}>{c.shopName}{c.distanceM !== null ? ` · ${formatDistance(c.distanceM)}` : ''}</Text>
''')

p.replace_once('apps/customer/src/home/CustomerWidgets.tsx',
'''      <TranslatedText numberOfLines={2} style={{ ...nativeText.h3 }} text={vendor.name} />
      <Text numberOfLines={1} style={{ ...nativeText.body }}>{rating === null ? t('v.new') : `★ ${rating} (${vendor.reviewCount})`} · {formatPrice(vendor.minPriceMinor)}</Text>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.xs }}>
''',
'''      <TranslatedText numberOfLines={2} style={{ ...nativeText.h3 }} text={vendor.name} />
      <Text numberOfLines={1} style={{ ...nativeText.body }}>{rating === null ? t('v.new') : `★ ${rating} (${vendor.reviewCount})`} · {formatPrice(vendor)}</Text>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.xs }}>
''')

p.replace_once('apps/customer/src/state/useActivityRows.ts',
'''        when: formatOrderTime(order) ?? formatLocalDateTime(order.createdAtMs, utcOffsetMinutes(order.timeZone, order.createdAtMs)),
        amount: formatMoney(order.totalMinor),
        finished: order.status === 'done' || order.status === 'cancelled',
''',
'''        when: formatOrderTime(order) ?? formatLocalDateTime(order.createdAtMs, utcOffsetMinutes(order.timeZone, order.createdAtMs)),
        amount: formatMoney(order.totalMinor, order.currency),
        finished: order.status === 'done' || order.status === 'cancelled',
''')

p.replace_once('apps/vendor/app/(tabs)/account.tsx',
'''        <MenuRow icon="pricetags-outline" label={t('vh.products')} onPress={() => router.push('/products')} />
        <MenuRow icon="time-outline" label={t('vh.hours')} onPress={() => router.push('/schedule')} />
''',
'''        <MenuRow icon="pricetags-outline" label={t('vh.products')} onPress={() => router.push('/products')} />
        <MenuRow icon="cash-outline" label={t('cur.title')} onPress={() => router.push('/currency')} />
        <MenuRow icon="bicycle-outline" label={t('dlv.title')} onPress={() => router.push('/delivery')} />
        <MenuRow icon="time-outline" label={t('vh.hours')} onPress={() => router.push('/schedule')} />
''')

p.replace_once('apps/vendor/app/(tabs)/requests.tsx',
'''  const apis = useApis();
  const [price, setPrice] = useState('');
''',
'''  const apis = useApis();
  const currency = useVendor().sync.shopCurrency?.currency ?? null;
  const [price, setPrice] = useState('');
''')

p.replace_once('apps/vendor/app/(tabs)/requests.tsx',
'''    if (!apis || busy) return;
    const priceMinor = parseMoney(price);
    if (priceMinor === null) { setProblem(t('vr.priceFormat')); return; }
''',
'''    if (!apis || busy) return;
    const priceMinor = parseMoney(price, currency);
    if (priceMinor === null) { setProblem(t('vr.priceFormat')); return; }
''')

p.replace_once('apps/vendor/app/(tabs)/requests.tsx',
'''      <Text style={{ ...nativeText.bodyMuted }}>
        {t('vr.line', { distance: formatDistance(request.distanceM), method: paymentLabel[request.paymentMethod], budget: request.budgetMinor !== null ? t('vr.budget', { amount: formatMoney(request.budgetMinor) }) : '', time: formatCountdown(requestSecondsLeft(request.expiresAtMs, nowMs)) })}
      </Text>
''',
'''      <Text style={{ ...nativeText.bodyMuted }}>
        {t('vr.line', { distance: formatDistance(request.distanceM), method: paymentLabel[request.paymentMethod], budget: request.budgetMinor !== null ? t('vr.budget', { amount: formatMoney(request.budgetMinor, request.currency) }) : '', time: formatCountdown(requestSecondsLeft(request.expiresAtMs, nowMs)) })}
      </Text>
''')

p.replace_once('apps/vendor/app/(tabs)/requests.tsx',
'''        <>
          <TextField kind="money" label={t('vr.yourPrice', { currency: currencyLabel() })} value={price} onChangeText={setPrice} keyboardType="decimal-pad" placeholder="400" />
          <TextField kind="integer" label={t('vr.minutes')} value={minutes} onChangeText={setMinutes} keyboardType="number-pad" />
''',
'''        <>
          <TextField kind="money" currency={currency ?? undefined} label={t('vr.yourPrice', { currency: currencyLabel(currency) })} value={price} onChangeText={setPrice} keyboardType="decimal-pad" placeholder="400" />
          <TextField kind="integer" label={t('vr.minutes')} value={minutes} onChangeText={setMinutes} keyboardType="number-pad" />
''')

p.replace_once('apps/vendor/app/_layout.tsx',
'''          <Stack.Screen name="products" options={{ title: t('vh.products') }} />
          <Stack.Screen name="schedule" options={{ title: t('vh.hours') }} />
''',
'''          <Stack.Screen name="products" options={{ title: t('vh.products') }} />
          <Stack.Screen name="currency" options={{ title: t('cur.title') }} />
          <Stack.Screen name="delivery" options={{ title: t('dlv.title') }} />
          <Stack.Screen name="schedule" options={{ title: t('vh.hours') }} />
''')

p.replace_once('apps/vendor/app/customers.tsx',
'''import { nativeText } from '@lelelolo/tokens';
import { daysAgo, formatMoney, type CustomerView } from '@lelelolo/types';
import { Button, Card, Screen } from '@lelelolo/ui';
''',
'''import { nativeText } from '@lelelolo/tokens';
import { daysAgo, formatTotals, type CustomerView } from '@lelelolo/types';
import { Button, Card, Screen } from '@lelelolo/ui';
''')

p.replace_once('apps/vendor/app/customers.tsx',
'''            <Text style={{ ...nativeText.h2 }}>{c.name === '' ? t('cust.noName') : c.name}</Text>
            <Text style={{ ...nativeText.bodyMuted }}>{t('cust.line', { jobs: c.jobs, amount: formatMoney(c.spentMinor) })}</Text>
            <Text style={{ ...nativeText.caption }}>{days === 0 ? t('cust.lastToday') : t('cust.lastDays', { n: days })}</Text>
''',
'''            <Text style={{ ...nativeText.h2 }}>{c.name === '' ? t('cust.noName') : c.name}</Text>
            <Text style={{ ...nativeText.bodyMuted }}>{t('cust.line', { jobs: c.jobs, amount: formatTotals(c.spent) })}</Text>
            <Text style={{ ...nativeText.caption }}>{days === 0 ? t('cust.lastToday') : t('cust.lastDays', { n: days })}</Text>
''')

p.replace_once('apps/vendor/app/earnings.tsx',
'''import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { barHeights, formatMoney, type Earnings } from '@lelelolo/types';
import { Button, Card, Screen, H2 } from '@lelelolo/ui';
''',
'''import { colors, radius, sizes, spacing, nativeText } from '@lelelolo/tokens';
import { barHeights, formatTotals, type Earnings } from '@lelelolo/types';
import { Button, Card, Screen, H2 } from '@lelelolo/ui';
''')

p.replace_once('apps/vendor/app/earnings.tsx',
'''  const heights = data ? barHeights(data.days.map((d) => d.amount_minor)) : [];
  const total = (label: string, v: { jobs: number; amount_minor: number }) => (
    <Card key={label}>
      <Text style={{ ...nativeText.caption }}>{label}</Text>
      <Text style={{ ...nativeText.h1 }}>{formatMoney(v.amount_minor)}</Text>
      <Text style={{ ...nativeText.caption }}>{t('earn.jobsCount', { n: v.jobs })}</Text>
''',
'''  const heights = data ? barHeights(data.days.map((d) => d.amount_minor)) : [];
  const total = (label: string, v: Earnings['total']) => (
    <Card key={label}>
      <Text style={{ ...nativeText.caption }}>{label}</Text>
      <Text style={{ ...nativeText.h1 }}>{formatTotals(v.amounts, data?.currency)}</Text>
      <Text style={{ ...nativeText.caption }}>{t('earn.jobsCount', { n: v.jobs })}</Text>
''')

p.replace_once('apps/vendor/app/earnings.tsx',
'''                {data.best_sellers.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t('earn.none')}</Text> : data.best_sellers.map((b) => (
                  <Text key={b.title} style={{ ...nativeText.body }}>{t('earn.bestLine', { title: b.title, n: b.quantity, amount: formatMoney(b.amount_minor) })}</Text>
                ))}
''',
'''                {data.best_sellers.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t('earn.none')}</Text> : data.best_sellers.map((b) => (
                  <Text key={b.title} style={{ ...nativeText.body }}>{t('earn.bestLine', { title: b.title, n: b.quantity, amount: formatTotals(b.amounts, data.currency) })}</Text>
                ))}
''')

p.replace_once('apps/vendor/app/orders/[id].tsx',
'''    if (!apis) return;
    const amount = parseMoney(extraPrice);
    if (amount === null) { setProblem(t('vd.amountFormat')); return; }
''',
'''    if (!apis) return;
    const amount = parseMoney(extraPrice, order.currency);
    if (amount === null) { setProblem(t('vd.amountFormat')); return; }
''')

p.replace_once('apps/vendor/app/orders/[id].tsx',
'''          <TextField label={t('vd.whatFor')} value={extraText} onChangeText={setExtraText} maxLength={200} />
          <TextField kind="money" label={t('vd.amount', { currency: currencyLabel() })} value={extraPrice} onChangeText={setExtraPrice} keyboardType="decimal-pad" placeholder="200" />
          <Button label={t('vd.sendToCustomer')} variant="secondary" onPress={() => { void propose(); }} />
''',
'''          <TextField label={t('vd.whatFor')} value={extraText} onChangeText={setExtraText} maxLength={200} />
          <TextField kind="money" currency={order.currency ?? undefined} label={t('vd.amount', { currency: currencyLabel(order.currency) })} value={extraPrice} onChangeText={setExtraPrice} keyboardType="decimal-pad" placeholder="200" />
          <Button label={t('vd.sendToCustomer')} variant="secondary" onPress={() => { void propose(); }} />
''')

p.replace_once('apps/vendor/app/shopfront.tsx',
'''import { useApis, useAuth } from '../src/state/AuthProvider';

''',
'''import { useApis, useAuth } from '../src/state/AuthProvider';
import { useVendor } from '../src/state/VendorProvider';

''')

p.replace_once('apps/vendor/app/shopfront.tsx',
'''    <Card>
      <Text style={{ ...nativeText.h3 }}>{offer.title} · {formatMoney(offer.priceMinor)}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
''',
'''    <Card>
      <Text style={{ ...nativeText.h3 }}>{offer.title} · {formatMoney(offer.priceMinor, offer.currency)}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
''')

p.replace_once('apps/vendor/app/shopfront.tsx',
'''  const { userId } = useAuth();
  const [description, setDescription] = useState('');
''',
'''  const { userId } = useAuth();
  const currency = useVendor().sync.shopCurrency?.currency ?? null;
  const [description, setDescription] = useState('');
''')

p.replace_once('apps/vendor/app/shopfront.tsx',
'''          <View key={c.id} style={{ gap: spacing.xs }}>
            <Text style={{ ...nativeText.body }}>{t('shop.coupons.line', { code: c.code, what: c.percentOff !== null ? t('shop.coupons.pct', { n: c.percentOff }) : t('shop.coupons.money', { amount: formatMoney(c.amountOffMinor ?? 0) }), used: c.usedCount })}</Text>
            <ToggleSwitch label={t('shop.coupons.on')} value={c.active} onValueChange={(on) => {
              const kind = c.percentOff !== null ? 'percent' : 'amount';
              void act(apis.shopFront.saveCoupon(c.id, { code: c.code, kind, value: String(c.percentOff ?? minorToPlain(c.amountOffMinor ?? 0)), minTotalMajor: minorToPlain(c.minTotalMinor), maxUses: c.maxUses === null ? '' : String(c.maxUses) }, on));
            }} />
''',
'''          <View key={c.id} style={{ gap: spacing.xs }}>
            <Text style={{ ...nativeText.body }}>{t('shop.coupons.line', { code: c.code, what: c.percentOff !== null ? t('shop.coupons.pct', { n: c.percentOff }) : t('shop.coupons.money', { amount: formatMoney(c.amountOffMinor ?? 0, c.currency) }), used: c.usedCount })}</Text>
            <ToggleSwitch label={t('shop.coupons.on')} value={c.active} onValueChange={(on) => {
              const kind = c.percentOff !== null ? 'percent' : 'amount';
              void act(apis.shopFront.saveCoupon(c.id, { code: c.code, kind, value: String(c.percentOff ?? minorToPlain(c.amountOffMinor ?? 0, c.currency)), minTotalMajor: minorToPlain(c.minTotalMinor, c.currency), maxUses: c.maxUses === null ? '' : String(c.maxUses) }, c.currency, on));
            }} />
''')

p.replace_once('apps/vendor/app/shopfront.tsx',
'''          <Chip label={t('shop.coupons.percent')} selected={draft.kind === 'percent'} onPress={() => setDraft({ ...draft, kind: 'percent' })} />
          <Chip label={t('shop.coupons.amount', { currency: currencyLabel() })} selected={draft.kind === 'amount'} onPress={() => setDraft({ ...draft, kind: 'amount' })} />
        </View>
        <TextField label={t('shop.coupons.value')} value={draft.value} onChangeText={(v) => setDraft({ ...draft, value: v })} keyboardType="number-pad" maxLength={6} />
        <TextField kind="integer" label={t('shop.coupons.min', { currency: currencyLabel() })} value={draft.minTotalMajor} onChangeText={(v) => setDraft({ ...draft, minTotalMajor: v })} keyboardType="number-pad" maxLength={6} />
        <TextField kind="integer" label={t('shop.coupons.max')} value={draft.maxUses} onChangeText={(v) => setDraft({ ...draft, maxUses: v })} keyboardType="number-pad" maxLength={5} />
        <Button label={t('shop.coupons.add')} onPress={() => { void act(apis.shopFront.saveCoupon(null, draft), () => setDraft(emptyCouponDraft)); }} />
      </Card>
''',
'''          <Chip label={t('shop.coupons.percent')} selected={draft.kind === 'percent'} onPress={() => setDraft({ ...draft, kind: 'percent' })} />
          <Chip label={t('shop.coupons.amount', { currency: currencyLabel(currency) })} selected={draft.kind === 'amount'} onPress={() => setDraft({ ...draft, kind: 'amount' })} />
        </View>
        <TextField label={t('shop.coupons.value')} value={draft.value} onChangeText={(v) => setDraft({ ...draft, value: v })} keyboardType="number-pad" maxLength={6} />
        <TextField kind="integer" label={t('shop.coupons.min', { currency: currencyLabel(currency) })} value={draft.minTotalMajor} onChangeText={(v) => setDraft({ ...draft, minTotalMajor: v })} keyboardType="number-pad" maxLength={6} />
        <TextField kind="integer" label={t('shop.coupons.max')} value={draft.maxUses} onChangeText={(v) => setDraft({ ...draft, maxUses: v })} keyboardType="number-pad" maxLength={5} />
        <Button label={t('shop.coupons.add')} onPress={() => { void act(apis.shopFront.saveCoupon(null, draft, currency), () => setDraft(emptyCouponDraft)); }} />
      </Card>
''')

p.replace_once('apps/vendor/src/components/ItemForm.tsx',
'''import { nativeText, spacing } from '@lelelolo/tokens';
import { discountProblem, isCalendarDay, minorToPlain, paymentLabel, paymentMethods, type ItemType, type PaymentMethodValue, type ServiceLocationValue } from '@lelelolo/types';
import { Button, Chip, TextField, ToggleSwitch } from '@lelelolo/ui';
import { currencyLabel, locationsFor, OfferDraftSchema, parseMoney, type OfferDraft } from '@lelelolo/vendor-core';
import { useEnabledPaymentMethods } from '../state/useEnabledPaymentMethods';

''',
'''import { nativeText, spacing } from '@lelelolo/tokens';
import { discountProblem, isCalendarDay, minorToPlain, paymentLabel, paymentMethods, readGroupDrafts, toGroupDrafts, type GroupDraft, type ItemType, type PaymentMethodValue, type ServiceLocationValue } from '@lelelolo/types';
import { Button, Chip, TextField, ToggleSwitch } from '@lelelolo/ui';
import { currencyLabel, formatMoney, locationsFor, needsNewPrice, OfferDraftSchema, parseMoney, type OfferDraft } from '@lelelolo/vendor-core';
import { useEnabledPaymentMethods } from '../state/useEnabledPaymentMethods';
import { OptionsEditor } from './OptionsEditor';

''')

p.replace_once('apps/vendor/src/components/ItemForm.tsx',
'''  item?: OfferDraft;
  busy: boolean;
''',
'''  item?: OfferDraft;
  /** The shop's currency; null while it is not known (then the Country's). */
  currency: string | null;
  busy: boolean;
''')

p.replace_once('apps/vendor/src/components/ItemForm.tsx',
'''/** Add or edit one service or product. A service has a duration, a product has stock. */
export const ItemForm = ({ type, item, busy, onSave, onCancel }: Props) => {
  const t = useT();
''',
'''/** Add or edit one service or product. A service has a duration, a product has stock. */
export const ItemForm = ({ type, item, currency, busy, onSave, onCancel }: Props) => {
  const t = useT();
''')

p.replace_once('apps/vendor/src/components/ItemForm.tsx',
'''  const [title, setTitle] = useState(item?.title ?? '');
  const [price, setPrice] = useState(item ? minorToPlain(item.priceMinor) : '');
  const [discount, setDiscount] = useState(item?.discountPriceMinor != null ? minorToPlain(item.discountPriceMinor) : '');
  const [discountEnds, setDiscountEnds] = useState(item?.discountEndsOn ?? '');
''',
'''  const [title, setTitle] = useState(item?.title ?? '');
  const stale = item !== undefined && needsNewPrice(item, currency); // typed in another currency: never offered as the new price
  const [price, setPrice] = useState(item && !stale ? minorToPlain(item.priceMinor, currency) : '');
  const [discount, setDiscount] = useState(!stale && item?.discountPriceMinor != null ? minorToPlain(item.discountPriceMinor, currency) : '');
  const [discountEnds, setDiscountEnds] = useState(item?.discountEndsOn ?? '');
''')

p.replace_once('apps/vendor/src/components/ItemForm.tsx',
'''  const [payments, setPayments] = useState<PaymentMethodValue[]>(item?.paymentMethods ?? ['cash']);
  const [error, setError] = useState<string | null>(null);
''',
'''  const [payments, setPayments] = useState<PaymentMethodValue[]>(item?.paymentMethods ?? ['cash']);
  const [options, setOptions] = useState<GroupDraft[]>(() => toGroupDrafts(item?.options ?? [], currency, !stale));
  const [error, setError] = useState<string | null>(null);
''')

p.replace_once('apps/vendor/src/components/ItemForm.tsx',
'''  const save = async () => {
    const priceMinor = parseMoney(price);
    if (priceMinor === null) { setError(t('vc.priceFormat')); return; }
    const discountMinor = discount.trim() === '' ? null : parseMoney(discount);
    if (discount.trim() !== '' && discountMinor === null) { setError(t('vc.priceFormat')); return; }
''',
'''  const save = async () => {
    const priceMinor = parseMoney(price, currency);
    if (priceMinor === null) { setError(t('vc.priceFormat')); return; }
    const discountMinor = discount.trim() === '' ? null : parseMoney(discount, currency);
    if (discount.trim() !== '' && discountMinor === null) { setError(t('vc.priceFormat')); return; }
''')

p.replace_once('apps/vendor/src/components/ItemForm.tsx',
'''    if (count !== null && (!Number.isInteger(count) || count < 0)) { setError(t('shop.stock.hint')); return; }
    const parsed = OfferDraftSchema.safeParse({
      ...item, type, title, priceMinor, discountPriceMinor: discountMinor, discountEndsOn: discountEnds.trim() === '' ? null : discountEnds.trim(), priceIsFrom: isFrom,
      durationMinutes: minutes, stock: count, serviceLocation: location, paymentMethods: payments.filter((m) => enabledPayments.includes(m)),
    });
''',
'''    if (count !== null && (!Number.isInteger(count) || count < 0)) { setError(t('shop.stock.hint')); return; }
    const groups = readGroupDrafts(options, currency);
    if (!groups.ok) { setError(t(groups.problem)); return; }
    const parsed = OfferDraftSchema.safeParse({
      ...item, type, title, priceMinor, currency: currency ?? item?.currency ?? (currencyLabel() || null), discountPriceMinor: discountMinor, discountEndsOn: discountEnds.trim() === '' ? null : discountEnds.trim(), priceIsFrom: isFrom,
      ...(stale ? { active: true } : {}), // typing the new price puts the item back on sale
      options: groups.groups, durationMinutes: minutes, stock: count, serviceLocation: location, paymentMethods: payments.filter((m) => enabledPayments.includes(m)),
    });
''')

p.replace_once('apps/vendor/src/components/ItemForm.tsx',
'''      <TextField label={t('vc.title')} value={title} onChangeText={setTitle} maxLength={120} />
      <TextField kind="money" label={t('vc.price', { currency: currencyLabel() })} value={price} onChangeText={setPrice} keyboardType="decimal-pad" placeholder="350" />
      <TextField kind="money" label={t('vc.discount', { currency: currencyLabel() })} value={discount} onChangeText={setDiscount} keyboardType="decimal-pad" />
      <TextField label={t('vc.discountEnds')} value={discountEnds} onChangeText={setDiscountEnds} keyboardType="numbers-and-punctuation" placeholder="2026-12-31" maxLength={10} />
''',
'''      <TextField label={t('vc.title')} value={title} onChangeText={setTitle} maxLength={120} />
      {stale && item ? <Text style={{ ...nativeText.caption }}>{t('vc.needsPrice', { currency: currencyLabel(currency), amount: formatMoney(item.priceMinor, item.currency) })}</Text> : null}
      <TextField kind="money" currency={currency ?? undefined} label={t('vc.price', { currency: currencyLabel(currency) })} value={price} onChangeText={setPrice} keyboardType="decimal-pad" placeholder="350" />
      <TextField kind="money" currency={currency ?? undefined} label={t('vc.discount', { currency: currencyLabel(currency) })} value={discount} onChangeText={setDiscount} keyboardType="decimal-pad" />
      <TextField label={t('vc.discountEnds')} value={discountEnds} onChangeText={setDiscountEnds} keyboardType="numbers-and-punctuation" placeholder="2026-12-31" maxLength={10} />
''')

p.replace_once('apps/vendor/src/components/ItemForm.tsx',
'''      </View>
      <Text style={{ ...nativeText.h3 }}>{t('vc.howPay')}</Text>
''',
'''      </View>
      <OptionsEditor groups={options} currency={currency} disabled={busy} onChange={setOptions} />
      <Text style={{ ...nativeText.h3 }}>{t('vc.howPay')}</Text>
''')

p.replace_once('apps/vendor/src/components/ItemManager.tsx',
'''import { Button, Card, confirmAction, PriceTag, Screen, ToggleSwitch } from '@lelelolo/ui';
import { formatMoney, isSameOffer, moveToProducts, type OfferDraft } from '@lelelolo/vendor-core';
import { useApis, useAuth } from '../state/AuthProvider';
''',
'''import { Button, Card, confirmAction, PriceTag, Screen, ToggleSwitch } from '@lelelolo/ui';
import { formatMoney, isSameOffer, moveToProducts, needsNewPrice, type OfferDraft } from '@lelelolo/vendor-core';
import { useApis, useAuth } from '../state/AuthProvider';
''')

p.replace_once('apps/vendor/src/components/ItemManager.tsx',
'''  const isProduct = type === 'product';
  const items = state.offers.filter((o) => o.type === type);
''',
'''  const isProduct = type === 'product';
  const currency = sync.shopCurrency?.currency ?? null;
  const items = state.offers.filter((o) => o.type === type);
''')

p.replace_once('apps/vendor/src/components/ItemManager.tsx',
'''        const facts = [
          `${o.priceIsFrom ? t('vc.from') : ''}${formatMoney(price.payMinor)}${!isProduct && o.durationMinutes ? t('vc.minShort', { n: o.durationMinutes }) : ''}`,
          LOCATION_LABEL[o.serviceLocation],
          ...(o.stock != null ? [`${t('shop.stock')}: ${o.stock}`] : []),
        ];
        if (editing && isSameOffer(editing, o)) {
''',
'''        const facts = [
          `${o.priceIsFrom ? t('vc.from') : ''}${formatMoney(price.payMinor, o.currency ?? currency)}${!isProduct && o.durationMinutes ? t('vc.minShort', { n: o.durationMinutes }) : ''}`,
          LOCATION_LABEL[o.serviceLocation],
          ...(o.options ?? []).map((g) => g.title),
          ...(o.stock != null ? [`${t('shop.stock')}: ${o.stock}`] : []),
        ];
        const stale = needsNewPrice(o, currency);
        if (editing && isSameOffer(editing, o)) {
''')

p.replace_once('apps/vendor/src/components/ItemManager.tsx',
'''            <Card key={o.id ?? `draft-${i}`}>
              <ItemForm type={type} item={editing} busy={busy} onCancel={() => setEditing(null)}
                onSave={async (next) => { const problem = await act(() => sync.saveItem(next, editing)); if (!problem) setEditing(null); return problem; }} />
''',
'''            <Card key={o.id ?? `draft-${i}`}>
              <ItemForm type={type} item={editing} currency={currency} busy={busy} onCancel={() => setEditing(null)}
                onSave={async (next) => { const problem = await act(() => sync.saveItem(next, editing)); if (!problem) setEditing(null); return problem; }} />
''')

p.replace_once('apps/vendor/src/components/ItemManager.tsx',
'''            <Text style={{ ...nativeText.h2 }}>{o.title}</Text>
            {price.discounted ? <PriceTag normal={formatMoney(o.priceMinor)} percent={price.percent} /> : null}
            <Text style={{ ...nativeText.bodyMuted }}>{facts.join(' · ')}</Text>
            <ToggleSwitch label={o.active ? t('vc.shown') : t('vc.hidden')} value={o.active} disabled={busy} onValueChange={(active) => { void change(o, { ...o, active }); }} />
            <Button label={t(isProduct ? 'vc.editProduct' : 'vc.editService')} variant="secondary" disabled={busy} onPress={() => setEditing(o)} />
''',
'''            <Text style={{ ...nativeText.h2 }}>{o.title}</Text>
            {price.discounted ? <PriceTag normal={formatMoney(o.priceMinor, o.currency ?? currency)} percent={price.percent} /> : null}
            <Text style={{ ...nativeText.bodyMuted }}>{facts.join(' · ')}</Text>
            {stale ? <Text style={{ ...nativeText.error }}>{t('vc.needsPrice', { currency: currency ?? '', amount: formatMoney(o.priceMinor, o.currency) })}</Text> : null}
            <ToggleSwitch label={o.active ? t('vc.shown') : t('vc.hidden')} value={o.active} disabled={busy || stale} onValueChange={(active) => { void change(o, { ...o, active }); }} />
            <Button label={t(isProduct ? 'vc.editProduct' : 'vc.editService')} variant="secondary" disabled={busy} onPress={() => setEditing(o)} />
''')

p.replace_once('apps/vendor/src/components/ItemManager.tsx',
'''            ) : <Text style={{ ...nativeText.caption }}>{t('vc.photo.saveFirst')}</Text>}
            {isProduct ? null : <Button label={t('vc.moveToProducts')} variant="secondary" disabled={busy} onPress={() => { void move(o); }} />}
            <Button label={t('vc.remove')} variant="secondary" disabled={busy} onPress={() => { void remove(o); }} />
''',
'''            ) : <Text style={{ ...nativeText.caption }}>{t('vc.photo.saveFirst')}</Text>}
            {isProduct || stale ? null : <Button label={t('vc.moveToProducts')} variant="secondary" disabled={busy} onPress={() => { void move(o); }} />}
            <Button label={t('vc.remove')} variant="secondary" disabled={busy} onPress={() => { void remove(o); }} />
''')

p.replace_once('apps/vendor/src/components/ItemManager.tsx',
'''      <Card>
        <ItemForm key={added} type={type} busy={busy} onSave={async (next) => { const problem = await act(() => sync.saveItem(next)); if (!problem) setAdded((n) => n + 1); return problem; }} />
      </Card>
''',
'''      <Card>
        <ItemForm key={added} type={type} currency={currency} busy={busy} onSave={async (next) => { const problem = await act(() => sync.saveItem(next)); if (!problem) setAdded((n) => n + 1); return problem; }} />
      </Card>
''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''import { AppState } from 'react-native';
import { shopPayload } from '@lelelolo/supabase';
import { isBlankShop, type OfferDraft, type VendorAction, type VendorState } from '@lelelolo/vendor-core';
''',
'''import { AppState } from 'react-native';
import { shopPayload, type ShopCurrency } from '@lelelolo/supabase';
import { isBlankShop, type OfferDraft, type VendorAction, type VendorState } from '@lelelolo/vendor-core';
''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''  removeItem: (offer: OfferDraft) => Promise<string | null>;
};
''',
'''  removeItem: (offer: OfferDraft) => Promise<string | null>;
  /** The shop's currency and the choices; null until it is loaded or when this shop is only on the phone (then the Country's currency). */
  shopCurrency: ShopCurrency | null;
  /** Changes the currency. The server hides every item until its new price is saved. Resolves to an error message or null. */
  changeCurrency: (currency: string) => Promise<string | null>;
};
''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''  const [message, setMessage] = useState<string | null>(null);
  const initialised = useRef<string | null>(null); // user id whose first load finished
''',
'''  const [message, setMessage] = useState<string | null>(null);
  const [shopCurrency, setShopCurrency] = useState<ShopCurrency | null>(null);
  const initialised = useRef<string | null>(null); // user id whose first load finished
''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''  }, [apis, dispatch]);

''',
'''  }, [apis, dispatch]);

  // The franchise or the Master may change the currency too, so it is read again with the approval decision.
  const loadCurrency = useCallback(async () => {
    if (!enabled || !apis) { setShopCurrency(null); return; }
    const r = await apis.shop.shopCurrency();
    if (r.ok) setShopCurrency((cur) => (JSON.stringify(cur) === JSON.stringify(r.data) ? cur : r.data));
  }, [enabled, apis]);
  useEffect(() => { void loadCurrency(); }, [loadCurrency, userId]);

''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''      });
      const seen = itemChanges.current;
''',
'''      });
      void loadCurrency();
      const seen = itemChanges.current;
''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''    return () => { clearInterval(timer); sub.remove(); };
  }, [enabled, apis, userId, dispatch]);

''',
'''    return () => { clearInterval(timer); sub.remove(); };
  }, [enabled, apis, userId, dispatch, loadCurrency]);

''')

p.replace_once('apps/vendor/src/state/ShopSync.tsx',
'''
  return { enabled, saving, message, submit, setOnline, saveItem, removeItem };
};
''',
'''
  const changeCurrency = useCallback(async (currency: string): Promise<string | null> => {
    if (!enabled || !apis || !userId) return translate('shop.stillLoading');
    itemChanges.current += 1;
    const r = await apis.shop.setShopCurrency(currency);
    itemChanges.current += 1;
    if (!r.ok) return r.message;
    const [, items] = await Promise.all([loadCurrency(), apis.shop.loadOffers(userId)]);
    if (items.ok) dispatch({ type: 'offers_loaded', offers: items.data });
    return items.ok ? null : items.message;
  }, [enabled, apis, userId, dispatch, loadCurrency]);

  return { enabled, saving, message, submit, setOnline, saveItem, removeItem, shopCurrency, changeCurrency };
};
''')

p.replace_once('apps/web/src/app/admin/countries/page.tsx',
'''import { AppearanceEditor } from '../../../components/AppearanceEditor';
import { CountryLanguages } from '../../../components/CountryLanguages';
import { Button, Card, Field, Muted, Notice, Row, Select, Switch, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
''',
'''import { AppearanceEditor } from '../../../components/AppearanceEditor';
import { CountryCurrencies } from '../../../components/CountryCurrencies';
import { CountryLanguages } from '../../../components/CountryLanguages';
import { ExchangeRates } from '../../../components/ExchangeRates';
import { Button, Card, Field, Muted, Notice, Row, Select, Switch, Table } from '../../../components/ui';
import { browserList, CURRENCIES } from '../../../lib/browserLists';
import { getClient } from '../../../lib/supabase';
''')

p.replace_once('apps/web/src/app/admin/countries/page.tsx',
'''const DISTANCE_UNITS = [{ value: 'km', label: 'Kilometres' }, { value: 'mi', label: 'Miles' }];
/** The browser's own lists of time zones and currencies; older browsers without them get a short list. */
const browserList = (kind: 'timeZone' | 'currency', fallback: string[]): string[] => {
  const fn = (Intl as unknown as { supportedValuesOf?: (k: string) => string[] }).supportedValuesOf;
  return fn ? fn(kind) : fallback;
};
const TIME_ZONES = Array.from(new Set(['UTC', ...browserList('timeZone', ['Asia/Bangkok'])]));
const CURRENCIES = browserList('currency', ['THB', 'USD', 'EUR', 'JPY', 'VND', 'IDR', 'MYR', 'SGD', 'PHP', 'CNY', 'INR', 'GBP', 'AUD']);
const choose = (all: string[], current: string) => [{ value: '', label: 'Choose' }, ...(current !== '' && !all.includes(current) ? [current, ...all] : all).map((v) => ({ value: v, label: v }))];
''',
'''const DISTANCE_UNITS = [{ value: 'km', label: 'Kilometres' }, { value: 'mi', label: 'Miles' }];
const TIME_ZONES = Array.from(new Set(['UTC', ...browserList('timeZone', ['Asia/Bangkok'])]));
const choose = (all: string[], current: string) => [{ value: '', label: 'Choose' }, ...(current !== '' && !all.includes(current) ? [current, ...all] : all).map((v) => ({ value: v, label: v }))];
''')

p.replace_once('apps/web/src/app/admin/countries/page.tsx',
'''        <Card title="Change a country's basics">
          <Muted>Pick a country, change its basics, then save. The currency is locked while a vendor in that country has an offer or an order.</Muted>
          <Select label="Country" value={editFor} onChange={pick} options={[{ value: '', label: 'Choose' }, ...list.map((c) => ({ value: c.id, label: c.name_en }))]} />
''',
'''        <Card title="Change a country's basics">
          <Muted>Pick a country, change its basics, then save. The currency is the default for new shops; shops that already exist keep their own.</Muted>
          <Select label="Country" value={editFor} onChange={pick} options={[{ value: '', label: 'Choose' }, ...list.map((c) => ({ value: c.id, label: c.name_en }))]} />
''')

p.replace_once('apps/web/src/app/admin/countries/page.tsx',
'''      {list.length > 0 ? <CountryLanguages countries={list} version={list.map((c) => c.default_language).join(',')} /> : null}

''',
'''      {list.length > 0 ? <CountryLanguages countries={list} version={list.map((c) => c.default_language).join(',')} /> : null}
      {list.length > 0 ? <CountryCurrencies countries={list} version={list.map((c) => c.currency).join(',')} /> : null}
      <ExchangeRates />

''')

p.replace_once('apps/web/src/app/shop/[id]/page.tsx',
'''import { useParams } from 'next/navigation';
import { PublicShopSchema, formatMoney, itemTypes, toItemType, type ItemType, type PublicShop } from '@lelelolo/types';
import { getClient } from '../../../lib/supabase';
''',
'''import { useParams } from 'next/navigation';
import { PublicShopSchema, deliveryFacts, formatMoney, toDeliverySettings, itemTypes, toItemType, type ItemType, type PublicShop } from '@lelelolo/types';
import { getClient } from '../../../lib/supabase';
''')

p.replace_once('apps/web/src/app/shop/[id]/page.tsx',
'''      <Muted>{shop.comes_to_you ? 'Comes to you.' : 'Visit the shop.'}{shop.address ? ` Address: ${shop.address}` : ''}</Muted>
      {parts.map((p) => (
''',
'''      <Muted>{shop.comes_to_you ? 'Comes to you.' : 'Visit the shop.'}{shop.address ? ` Address: ${shop.address}` : ''}</Muted>
      {shop.delivery && shop.currency ? <Muted>{deliveryFacts(toDeliverySettings({ ...shop.delivery, currency: shop.currency })).join(' · ')}</Muted> : null}
      {parts.map((p) => (
''')

p.replace_once('apps/web/src/app/shop/[id]/page.tsx',
'''              {g.title ? <Muted>{g.title}</Muted> : null}
              {g.items.map((o) => <div key={o.id}>{o.title} · {o.discount_price_minor != null ? <><b>{formatMoney(o.discount_price_minor)}</b> <s>{formatMoney(o.price_minor)}</s>{o.discount_percent ? ` -${o.discount_percent}%` : ''}</> : formatMoney(o.price_minor)}{o.sold_out ? ' (sold out)' : ''}</div>)}
            </div>
''',
'''              {g.title ? <Muted>{g.title}</Muted> : null}
              {g.items.map((o) => <div key={o.id}>{o.title} · {o.discount_price_minor != null ? <><b>{formatMoney(o.discount_price_minor, shop.currency)}</b> <s>{formatMoney(o.price_minor, shop.currency)}</s>{o.discount_percent ? ` -${o.discount_percent}%` : ''}</> : formatMoney(o.price_minor, shop.currency)}{o.sold_out ? ' (sold out)' : ''}{(o.options ?? []).map((x) => <Muted key={x.title}>{x.title}: {x.choices.map((c) => (c.extra_minor > 0 ? `${c.title} +${formatMoney(c.extra_minor, shop.currency)}` : c.title)).join(', ')}</Muted>)}</div>)}
            </div>
''')

p.replace_once('apps/web/src/components/Stats.tsx',
'''import { spacing } from '@lelelolo/tokens';
import { formatMoney } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
''',
'''import { spacing } from '@lelelolo/tokens';
import { formatTotals, type MoneyTotals } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
''')

p.replace_once('apps/web/src/components/Stats.tsx',
'''
type StatsRow = { vendors_total: number; vendors_pending: number; vendors_approved: number; vendors_online: number; customers: number; orders_30d: number; orders_done_30d: number; gross_done_30d_minor: number };

''',
'''
type StatsRow = { vendors_total: number; vendors_pending: number; vendors_approved: number; vendors_online: number; customers: number; orders_30d: number; orders_done_30d: number; gross_done_30d: MoneyTotals };

''')

p.replace_once('apps/web/src/components/Stats.tsx',
'''          <StatCard label="Done, last 30 days" value={String(s.orders_done_30d)} hint="Last 30 days" tone="success" />
          <StatCard label="Value done, last 30 days" value={formatMoney(Number(s.gross_done_30d_minor))} hint="Last 30 days" tone="muted" />
        </StatGrid>
''',
'''          <StatCard label="Done, last 30 days" value={String(s.orders_done_30d)} hint="Last 30 days" tone="success" />
          <StatCard label="Value done, last 30 days" value={formatTotals(s.gross_done_30d)} hint="Last 30 days" tone="muted" />
        </StatGrid>
''')

p.replace_once('apps/web/src/lib/nav.ts',
'''  { href: '/franchise/rules', label: 'Order rules', area: 'franchise', group: 'My franchise' },
  { href: '/franchise/pro', label: 'Vendors and Pro', area: 'franchise', group: 'Vendors' },
''',
'''  { href: '/franchise/rules', label: 'Order rules', area: 'franchise', group: 'My franchise' },
  { href: '/franchise/vendor-rules', label: 'Vendor rules', area: 'franchise', group: 'My franchise' },
  { href: '/franchise/pro', label: 'Vendors and Pro', area: 'franchise', group: 'Vendors' },
''')

p.replace_once('docs/MASTER_PLAN.md',
'''| **Kitchen / BackStore**, **New**, **Preparing**, **Ready**, **Manual**, **Auto**, **Shop staff** | The fourth app: "Kitchen" for restaurants, "BackStore" for shops; its order lists; the two ways to arrange a driver; the people who use it | "Vendors of every kind, control levels and Kitchen / BackStore" (section 7); approved 2026-12-30; not built yet |
| **Vendor rules**, **Add vendor**, **Add many vendors**, **Vendor limit**, **May add vendors**, **May approve vendors**, **Move to another franchise**, **Suspend**, **Restore** | Website: what a franchise lets its vendors do; adding vendors; what the Master lets a franchise do; the Master's and franchise's actions on a vendor | Same section; approved 2026-12-30; not built yet |
| **Options**, **Delivery fee**, **Minimum order**, **Upload products** | Vendor app and website: choices on an item, the shop's delivery price and smallest order, adding products from a file | Same section; approved 2026-12-30; not built yet |

''',
'''| **Kitchen / BackStore**, **New**, **Preparing**, **Ready**, **Manual**, **Auto**, **Shop staff** | The fourth app: "Kitchen" for restaurants, "BackStore" for shops; its order lists; the two ways to arrange a driver; the people who use it | "Vendors of every kind, control levels and Kitchen / BackStore" (section 7); approved 2026-12-30; not built yet |
| **Vendor rules**, **Add vendor**, **Add many vendors**, **Vendor limit**, **May add vendors**, **May approve vendors**, **Move to another franchise**, **Suspend**, **Restore** | Website: what a franchise lets its vendors do; adding vendors; what the Master lets a franchise do; the Master's and franchise's actions on a vendor | Same section; approved 2026-12-30; the Vendor rules page exists with currency and delivery fee only (2026-12-30), the rest is not built yet |
| **Options** (option group, choice, Pick one, Pick several, Extra price) | Vendor app, add or edit a service or product: groups of choices, each choice with its own extra price. Customer app: Choose options, Add to order. Website shop page: the options of each item | "Vendors of every kind, control levels and Kitchen / BackStore" (section 7); approved 2026-12-30; built (migration 0112) |
| **Delivery fee**, **Fixed fee**, **By distance** (Starting price, Price per km), **Free delivery over**, **Delivery distance limit**, **Minimum order**, **Vendor may change delivery fee** | Vendor app, Account, Delivery fee; website, My franchise, Vendor rules (one fee for all vendors, or one vendor); customer app, the line above the total | Same section; approved 2026-12-30; built (migration 0112) |
| **Shop currency**, **Currencies offered**, **Exchange rate**, **Vendor may change currency** | Vendor app, Account, Shop currency; website, Admin, Country settings (Currencies offered, Exchange rate); website, My franchise, Vendor rules (default for new shops, the switch, one vendor) | Section 4, Country basics, Prices; approved 2026-12-30; built (migration 0111) |
| **Upload products** | Vendor app and website: adding products from a file | "Vendors of every kind, control levels and Kitchen / BackStore" (section 7); approved 2026-12-30; not built yet |

''')

p.replace_once('docs/MASTER_PLAN.md',
'''- The apps and the website read these through one shared helper. No screen writes a currency symbol, the word baht or a time zone in code.
- Prices: each offer saves its currency and each order saves the currency it was placed in. Nothing is converted. A Vendor's currency is the one of their Country, shown read-only next to the price fields. The Master cannot change a Country's currency once a Vendor in it has an offer.
- Launching in Bangkok in Thai and English is the first rollout, not a limit of the design. Opening another Country is a Master setting plus a legal check (Release 6).
''',
'''- The apps and the website read these through one shared helper. No screen writes a currency symbol, the word baht or a time zone in code.
- Prices: each offer saves its currency and each order saves the currency it was placed in. Nothing is converted. (Changed 2026-12-30 by the user; before, a Vendor's currency was the one of their Country.) Each shop has one **Shop currency** for all its prices, coupons and its delivery fee. The Master sets the **Currencies offered** in each Country and the Country's default; the franchise sets the default for its new shops and the switch **Vendor may change currency**; the vendor picks from the offered ones when allowed; the higher level wins. Changing it never converts a price: every item is hidden until its new price is typed, and delivery stops until the fee is typed again. Orders keep the currency they were placed in. Reports show one total per currency, never added together. The Master types the **Exchange rate** by hand; it only compares shops (Lowest price, the price filter, the "about" amount) and never charges anyone.
- Launching in Bangkok in Thai and English is the first rollout, not a limit of the design. Opening another Country is a Master setting plus a legal check (Release 6).
''')

p.replace_once('docs/MASTER_PLAN.md',
'''### Vendors of every kind, control levels and Kitchen / BackStore (decided 2026-12-30 by the user)
**Build order:** 1 Services and Products, 2 Options, Delivery fee and Minimum order, 3 Kitchen / BackStore with Manual, 4 Auto, 5 Franchise control and Vendor rules, 6 supermarket tools.
- **Services and Products are separate.** Two screens in the vendor app, two parts on the shop page (customer app and website). A product has Stock and no duration, and never uses the vendor's booking time; an order with only products has no time slot. One order can hold both.
- **Restaurants:** Options on an item (size, spice level, extras), a Delivery fee and a Minimum order. **Supermarkets:** Upload products from a file, search inside the shop, and higher limits (today 200 items per shop and 20 different items per order). The category decides which tools a vendor sees; the Master sets that per category. Licences for food, alcohol and medicine are checked per country.
- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
''',
'''### Vendors of every kind, control levels and Kitchen / BackStore (decided 2026-12-30 by the user)
**Build order:** 1 Services and Products (built), 2 Options, Delivery fee and Minimum order, with Shop currency (built 2026-12-30), 3 Kitchen / BackStore with Manual, 4 Auto, 5 Franchise control and Vendor rules, 6 supermarket tools.
- **Services and Products are separate.** Two screens in the vendor app, two parts on the shop page (customer app and website). A product has Stock and no duration, and never uses the vendor's booking time; an order with only products has no time slot. One order can hold both.
- **Restaurants:** Options on an item (size, spice level, extras), a Delivery fee and a Minimum order. **Supermarkets:** Upload products from a file, search inside the shop, and higher limits (today 200 items per shop and 20 different items per order). The category decides which tools a vendor sees; the Master sets that per category. Licences for food, alcohol and medicine are checked per country.
- **Delivery fee and Minimum order:** the vendor chooses Fixed fee or By distance (a starting price plus a price per km), and may add Free delivery over, a Delivery distance limit and a Minimum order. The franchise can set it for one vendor or for all, and the switch Vendor may change delivery fee decides whether vendors may change it; the Master can always override. The server works the fee out, the customer sees it on its own line before ordering, and it is locked with the order. Pickup and "Vendor comes to me" have no fee and no minimum. Coupons never lower the fee; the minimum and the free delivery amount look at the items before a coupon. By distance uses the straight line from the shop (every started km counts as a whole km) and needs the customer to share their location; road distance comes later with the Google key.
- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
''')

p.replace_once('docs/STATUS.md',
'''## Current position
- Services and Products (2026-12-30, patch 299, migration 0110 applied to TEST 2026-12-30: the functions match the file, and a rolled-back trial of add, order, edit and remove passed): the vendor app has two screens, Services and Products (they replace the catalog screen), with Edit service, Edit product and Move to Products; a product has Stock and no duration. Each item is saved on its own (save_offer, remove_offer) and the server's list wins, so a phone with an old copy no longer undoes changes made elsewhere. The customer order screen and the website shop page show two parts; an order with only products has no time slot and is picked up or delivered. Bugs fixed on the way: items never got the type product, so the Products filter found none; a removed item came back as hidden on a new phone (removed_at); saving an item could undo stock sold meanwhile. ORDER MATTERS on any other project: apply 0110 before running the new apps (they read offers.removed_at). Tested 2026-12-30 with the real screens of both apps and the website in a browser, against a local copy of the database (all migrations, real permissions): checklist item 95 passes, in English, and the Products screen opens in Thai. Not run on a phone or the Simulator; photos and live updates were not part of that run. Still open: the shop's own details (name, hours) are still saved from the phone's copy, to be fixed before franchise editing.
- Plan change (2026-12-30, docs only): vendors can be restaurants and supermarkets; control levels Master, Franchise, Vendor with Vendor rules; a fourth app Kitchen / BackStore (one app, two names). See "Vendors of every kind" in MASTER_PLAN section 7 for the build order. Not built. Gaps found the same day: the customer shop page shows no description, address or opening hours and asks for sign-in before showing services (the plan says customers browse without logging in); the web shop address is /shop/<id>, the plan says /s/<shop-name>; Share in the customer app sends a lelelolo:// link.
- Next step: try checklist item 95 on a phone, then Options, Delivery fee and Minimum order.
- Text like Grab (2026-12-18, patch 274): the text scale is now 12 / 15 / 17 / 20 / 26, measured from 36 Grab screenshots (docs/GRAB_STYLE_AUDIT.md). Seen only in tests: reload the Simulator and check. Controls (chips, pills, tab icon) were measured too and left alone: Grab's pills are not one size. Not verified: any screen on a phone.
''',
'''## Current position
- Shop currency, Delivery fee, Minimum order and Options (2026-12-30, patch 303, migrations 0111 and 0112, NOT yet applied to TEST; the vendor app, the customer's request screens and the website's new cards need them). Checked in a browser against a local database with shops in THB, USD and JPY, not on a phone. Vendor rules exists as a page with currency and delivery fee only. Choices made while building, to confirm: a started km counts as a whole km; the minimum order and Free delivery over look at the items before a coupon; a shop that never set a fee delivers for free; after a currency change, saving a new price puts the item back on sale. Known gap: the price filter steps (300, 500, 1000, 2000) are the same numbers in every currency.
- Services and Products (2026-12-30, patch 299, migration 0110 applied to TEST 2026-12-30: the functions match the file, and a rolled-back trial of add, order, edit and remove passed): the vendor app has two screens, Services and Products (they replace the catalog screen), with Edit service, Edit product and Move to Products; a product has Stock and no duration. Each item is saved on its own (save_offer, remove_offer) and the server's list wins, so a phone with an old copy no longer undoes changes made elsewhere. The customer order screen and the website shop page show two parts; an order with only products has no time slot and is picked up or delivered. Bugs fixed on the way: items never got the type product, so the Products filter found none; a removed item came back as hidden on a new phone (removed_at); saving an item could undo stock sold meanwhile. ORDER MATTERS on any other project: apply 0110 before running the new apps (they read offers.removed_at). Tested 2026-12-30 with the real screens of both apps and the website in a browser, against a local copy of the database (all migrations, real permissions): checklist item 95 passes, in English, and the Products screen opens in Thai. Not run on a phone or the Simulator; photos and live updates were not part of that run. Still open: the shop's own details (name, hours) are still saved from the phone's copy, to be fixed before franchise editing.
- Plan change (2026-12-30, docs only): vendors can be restaurants and supermarkets; control levels Master, Franchise, Vendor with Vendor rules; a fourth app Kitchen / BackStore (one app, two names). See "Vendors of every kind" in MASTER_PLAN section 7 for the build order. Not built. Gaps found the same day: the customer shop page shows no description, address or opening hours and asks for sign-in before showing services (the plan says customers browse without logging in); the web shop address is /shop/<id>, the plan says /s/<shop-name>; Share in the customer app sends a lelelolo:// link.
- Next step: apply migrations 0111 and 0112 to TEST (needs the user's OK), then the Kitchen / BackStore app with Manual.
- Text like Grab (2026-12-18, patch 274): the text scale is now 12 / 15 / 17 / 20 / 26, measured from 36 Grab screenshots (docs/GRAB_STYLE_AUDIT.md). Seen only in tests: reload the Simulator and check. Controls (chips, pills, tab icon) were measured too and left alone: Grab's pills are not one size. Not verified: any screen on a phone.
''')

p.replace_once('docs/TEST_CHECKLIST.md',
'''95. [ ] Home like Grab: Home (Thai dummy data): the services that have a live discount (for example Plumbing and Cleaning) show a small badge like -20% on the icon; services without one show none. Website, Promos: make a Hero promo with a picture and a Promo promo: on Home the picture comes first with the title and a round chevron under it and the text line, then the other promos as a sideways row of cards. Remove the Hero: the usual one-card carousel comes back. A Hero without a picture looks like a normal card.
95. [ ] Services and Products (migration 0110 on TEST first): Vendor app, Account shows Services and Products. Add a service (60 minutes) and a product (Stock 5, I deliver); each appears only in its own list. Edit product: change the price only and Save; the stock stays. Move to Products on a service: it moves and loses its minutes. Remove an item, sign out and in: it does not come back. Customer app, the shop: two parts, the product shows no minutes; add only the product: no time slot, only pick up or deliver; add both: the time is the service's time only. After ordering 2, the vendor's Stock says 3 within 30 seconds. Look Around, Filters, Products: the shop shows. Website shop page: the same two parts.
''',
'''95. [ ] Home like Grab: Home (Thai dummy data): the services that have a live discount (for example Plumbing and Cleaning) show a small badge like -20% on the icon; services without one show none. Website, Promos: make a Hero promo with a picture and a Promo promo: on Home the picture comes first with the title and a round chevron under it and the text line, then the other promos as a sideways row of cards. Remove the Hero: the usual one-card carousel comes back. A Hero without a picture looks like a normal card.
97. [ ] Delivery fee and Options (migration 0112 on TEST first): Vendor app, Products, Edit product: Add option group Size (Pick one: Small, Large +20) and Extras (Pick several: Egg +10), Save. Account, Delivery fee: Fixed fee 40, Free delivery over 500, Save. Customer app, the shop: Choose options does not add before a Size is picked; Large and Egg shows the price with both; the same item with other choices is a second line; Deliver to me shows Delivery fee on its own line, pickup does not; over 500 it says Free delivery. After ordering, the order page lists the choices and the fee. Set By distance with a limit and a minimum: the customer must share the location, a far customer and a small order get a plain message. Website, Vendor rules: switch off Vendor may change delivery fee: the vendor app shows Set by your franchise.
96. [ ] Shop currency (migration 0111 on TEST first): Website, Admin, Country settings: Currencies offered: add USD and JPY to Thailand; Exchange rate: THB and JPY. Vendor app, Account, Shop currency: choose USD and confirm: every item is hidden and asks for a new price; the old price is not filled in; typing it puts the item back on sale. The customer sees dollars, old orders stay in baht. Look Around with Lowest price puts shops with different currencies in the right order and shows "about" the amount in baht. Earnings shows baht and dollars side by side, not added. Website, Vendor rules: switch off Vendor may change currency: the vendor app shows Set by your franchise; the franchise can still change one vendor.
95. [ ] Services and Products (migration 0110 on TEST first): Vendor app, Account shows Services and Products. Add a service (60 minutes) and a product (Stock 5, I deliver); each appears only in its own list. Edit product: change the price only and Save; the stock stays. Move to Products on a service: it moves and loses its minutes. Remove an item, sign out and in: it does not come back. Customer app, the shop: two parts, the product shows no minutes; add only the product: no time slot, only pick up or deliver; add both: the time is the service's time only. After ordering 2, the vendor's Stock says 3 within 30 seconds. Look Around, Filters, Products: the shop shows. Website shop page: the same two parts.
''')

p.replace_once('packages/db-tests/src/countrySettings.test.ts',
'''  });
  it('the currency cannot change once vendors there have offers, but a country with none can change', async () => {
    expect(await errorOf(db, ID.master, `update countries set currency = 'USD' where code = 'TH'`)).toContain('cannot change');
    await su(VN);
''',
'''  });
  it('the currency is only the default for new shops, so it can change; existing shops keep theirs', async () => {
    expect(await errorOf(db, ID.master, `update countries set currency = 'USD' where code = 'TH'`)).toBeNull();
    expect((await db.query<{ currency: string }>(`select currency from vendors where id = '${ID.vendorA}'`)).rows[0]!.currency).toBe('THB');
    await su(VN);
''')

p.replace_once('packages/db-tests/src/countrySettings.test.ts',
'''  });
  it('offers and orders take the currency of their vendor country, whatever the app sends', async () => {
    await su(`${VN}; update franchises set country_id = (select id from countries where code = 'VN') where id = '${ID.fB}'`);
''',
'''  });
  it('offers and orders take the currency of their shop, whatever the app sends', async () => {
    await su(`${VN}; update franchises set country_id = (select id from countries where code = 'VN') where id = '${ID.fB}'`);
''')

p.replace_once('packages/db-tests/src/earnings.test.ts',
'''
type Totals = { jobs: number; amount_minor: number };
type Earnings = { today: Totals; week: Totals; month: Totals; total: Totals; cancelled_month: number; visits_month: number; days: { day: string; jobs: number; amount_minor: number; visits: number }[]; best_sellers: { title: string; quantity: number; amount_minor: number }[] };
''',
'''
type Totals = { jobs: number; amounts: { currency: string; amount_minor: number }[] };
type Earnings = { today: Totals; week: Totals; month: Totals; total: Totals; cancelled_month: number; visits_month: number; days: { day: string; jobs: number; amount_minor: number; visits: number }[]; best_sellers: { title: string; quantity: number; amount_minor: number }[] };
''')

p.replace_once('packages/db-tests/src/earnings.test.ts',
'''    const e = await earnings();
    expect(e.today).toEqual({ jobs: 1, amount_minor: 1200 });
    expect(e.week).toEqual({ jobs: 2, amount_minor: 1700 });
    expect(e.month).toEqual({ jobs: 3, amount_minor: 2400 });
    expect(e.total).toEqual({ jobs: 4, amount_minor: 3300 });
    expect(e.cancelled_month).toBe(1);
''',
'''    const e = await earnings();
    expect(e.today).toEqual({ jobs: 1, amounts: [{ currency: 'THB', amount_minor: 1200 }] });
    expect(e.week).toEqual({ jobs: 2, amounts: [{ currency: 'THB', amount_minor: 1700 }] });
    expect(e.month).toEqual({ jobs: 3, amounts: [{ currency: 'THB', amount_minor: 2400 }] });
    expect(e.total).toEqual({ jobs: 4, amounts: [{ currency: 'THB', amount_minor: 3300 }] });
    expect(e.cancelled_month).toBe(1);
''')

p.replace_once('packages/db-tests/src/earnings.test.ts',
'''      ('${a}','${ID.fA}','Tap repair',500,2), ('${b}','${ID.fA}','Tap repair',500,1), ('${b}','${ID.fA}','Pipe check',300,1), ('${c}','${ID.fA}','Cancelled thing',100,9)`);
    expect((await earnings()).best_sellers).toEqual([{ title: 'Tap repair', quantity: 3, amount_minor: 1500 }, { title: 'Pipe check', quantity: 1, amount_minor: 300 }]);
  });
''',
'''      ('${a}','${ID.fA}','Tap repair',500,2), ('${b}','${ID.fA}','Tap repair',500,1), ('${b}','${ID.fA}','Pipe check',300,1), ('${c}','${ID.fA}','Cancelled thing',100,9)`);
    expect((await earnings()).best_sellers).toEqual([{ title: 'Tap repair', quantity: 3, amounts: [{ currency: 'THB', amount_minor: 1500 }] }, { title: 'Pipe check', quantity: 1, amounts: [{ currency: 'THB', amount_minor: 300 }] }]);
  });
''')

p.replace_once('packages/db-tests/src/earnings.test.ts',
'''    const other = (await as<{ e: Earnings }>(db, ID.vendorA2, `select public.my_earnings(7) as e`))[0]!.e;
    expect(other.total).toEqual({ jobs: 0, amount_minor: 0 });
    expect(await errorOf(db, ID.custA, `select public.my_earnings(7)`)).toMatch(/only providers/);
''',
'''    const other = (await as<{ e: Earnings }>(db, ID.vendorA2, `select public.my_earnings(7) as e`))[0]!.e;
    expect(other.total).toEqual({ jobs: 0, amounts: [] });
    expect(await errorOf(db, ID.custA, `select public.my_earnings(7)`)).toMatch(/only providers/);
''')

p.replace_once('packages/db-tests/src/earnings.test.ts',
'''describe('customers and rebook reminders', () => {
  const customers = async () => (await as<{ c: { customer_id: string; jobs: number; spent_minor: number; can_remind: boolean; last_reminder_at: string | null }[] }>(db, ID.vendorA, `select public.my_customers() as c`))[0]!.c;
  const outbox = async (user: string) => (await db.query<{ title: string; title_th: string; data: Record<string, unknown> }>(`select title, (select r.title from app.render_message(data->>'messageKey', 'th', coalesce(data->'messageParams', '{}'::jsonb)) r) as title_th, data from push_outbox where user_id = '${user}'`)).rows;
''',
'''describe('customers and rebook reminders', () => {
  const customers = async () => (await as<{ c: { customer_id: string; jobs: number; spent: unknown; can_remind: boolean; last_reminder_at: string | null }[] }>(db, ID.vendorA, `select public.my_customers() as c`))[0]!.c;
  const outbox = async (user: string) => (await db.query<{ title: string; title_th: string; data: Record<string, unknown> }>(`select title, (select r.title from app.render_message(data->>'messageKey', 'th', coalesce(data->'messageParams', '{}'::jsonb)) r) as title_th, data from push_outbox where user_id = '${user}'`)).rows;
''')

p.replace_once('packages/db-tests/src/earnings.test.ts',
'''    expect(list).toHaveLength(1);
    expect(list[0]).toMatchObject({ customer_id: ID.custA, jobs: 2, spent_minor: 1600, can_remind: true, last_reminder_at: null });
    expect(await errorOf(db, ID.custA, `select public.my_customers()`)).toMatch(/only providers/);
''',
'''    expect(list).toHaveLength(1);
    expect(list[0]).toMatchObject({ customer_id: ID.custA, jobs: 2, spent: [{ currency: 'THB', amount_minor: 1600 }], can_remind: true, last_reminder_at: null });
    expect(await errorOf(db, ID.custA, `select public.my_customers()`)).toMatch(/only providers/);
''')

p.replace_once('packages/db-tests/src/harness.ts',
'''  await db.exec(migration('0110_services_and_products.sql'));
  await db.exec(`
''',
'''  await db.exec(migration('0110_services_and_products.sql'));
  await db.exec(migration('0111_shop_currency.sql'));
  await db.exec(migration('0112_delivery_and_options.sql'));
  await db.exec(`
''')

p.replace_once('packages/db-tests/src/messageSeed.test.ts',
'''    const { rows } = await su(`select m.key, m.title_en, m.body_en, t.title as title_th, t.body as body_th from message_templates m left join message_template_texts t on t.key = m.key and t.language_code = 'th' order by m.key`);
    expect(rows.length).toBe(48);
    for (const r of rows) {
''',
'''    const { rows } = await su(`select m.key, m.title_en, m.body_en, t.title as title_th, t.body as body_th from message_templates m left join message_template_texts t on t.key = m.key and t.language_code = 'th' order by m.key`);
    expect(rows.length).toBe(50);
    for (const r of rows) {
''')

p.replace_once('packages/db-tests/src/shopfront.test.ts',
'''    const shop = (await as<{ s: Record<string, unknown> }>(db, 'anon', `select public.public_shop('${ID.vendorA}') as s`))[0]!.s;
    expect(Object.keys(shop).sort()).toEqual(['address', 'banner_path', 'comes_to_you', 'description', 'founding', 'id', 'logo_path', 'offers', 'online', 'profile_photo_path', 'rating', 'schedule', 'sections', 'shop_name', 'theme_color', 'verified']);
    expect(shop.shop_name).toBe('Shop A');
''',
'''    const shop = (await as<{ s: Record<string, unknown> }>(db, 'anon', `select public.public_shop('${ID.vendorA}') as s`))[0]!.s;
    expect(Object.keys(shop).sort()).toEqual(['address', 'banner_path', 'comes_to_you', 'currency', 'delivery', 'description', 'founding', 'id', 'logo_path', 'offers', 'online', 'profile_photo_path', 'rating', 'schedule', 'sections', 'shop_name', 'theme_color', 'verified']);
    expect(shop.shop_name).toBe('Shop A');
''')

p.replace_once('packages/discovery/src/rows.ts',
'''import { z } from 'zod';
import { ScheduleSlotSchema } from '@lelelolo/types';
import type { VendorListing } from './search';
''',
'''import { z } from 'zod';
import { convertMinor, ScheduleSlotSchema, type ExchangeRates } from '@lelelolo/types';
import type { VendorListing } from './search';
''')

p.replace_once('packages/discovery/src/rows.ts',
'''});
export const OfferPriceRowSchema = z.object({ vendor_id: z.string().uuid(), price_minor: z.number().int(), type: z.string().optional() });
export const RatingRowSchema = z.object({ vendor_id: z.string().uuid(), review_count: z.number().int(), rating_average: z.coerce.number().nullable() });
''',
'''});
export const OfferPriceRowSchema = z.object({ vendor_id: z.string().uuid(), price_minor: z.number().int(), currency: z.string().length(3).optional(), type: z.string().optional() });
export const RatingRowSchema = z.object({ vendor_id: z.string().uuid(), review_count: z.number().int(), rating_average: z.coerce.number().nullable() });
''')

p.replace_once('packages/discovery/src/rows.ts',
''' * Ratings come from vendor_rating_stats (a shop with no row has none). The verified flag is set by the verification review (migration 0027).
 * A vendor offering both services and products can be found under either; one with no offers counts as a service.
''',
''' * Ratings come from vendor_rating_stats (a shop with no row has none). The verified flag is set by the verification review (migration 0027).
 * All items on sale in one shop have the shop's currency, so the lowest price is found without converting.
 * A vendor offering both services and products can be found under either; one with no offers counts as a service.
''')

p.replace_once('packages/discovery/src/rows.ts',
'''  ranks: readonly z.infer<typeof RankRowSchema>[] = [],
): VendorListing[] => {
''',
'''  ranks: readonly z.infer<typeof RankRowSchema>[] = [],
  /** The viewer's currency and the Master's rates, so shops with different currencies can be compared. */
  compare: { currency: string | null; rates: ExchangeRates } = { currency: null, rates: new Map() },
): VendorListing[] => {
''')

p.replace_once('packages/discovery/src/rows.ts',
'''  const rating = new Map(ratings.map((r) => [r.vendor_id, r] as const));
  const minPrice = new Map<string, number>();
  const kinds = new Map<string, Set<'service' | 'product'>>();
''',
'''  const rating = new Map(ratings.map((r) => [r.vendor_id, r] as const));
  const minPrice = new Map<string, { minor: number; currency: string | null }>();
  const kinds = new Map<string, Set<'service' | 'product'>>();
''')

p.replace_once('packages/discovery/src/rows.ts',
'''    const cur = minPrice.get(o.vendor_id);
    if (cur === undefined || o.price_minor < cur) minPrice.set(o.vendor_id, o.price_minor);
  }
''',
'''    const cur = minPrice.get(o.vendor_id);
    if (cur === undefined || o.price_minor < cur.minor) minPrice.set(o.vendor_id, { minor: o.price_minor, currency: o.currency ?? null });
  }
''')

p.replace_once('packages/discovery/src/rows.ts',
'''    if (v.category_id === null || v.lat === null || v.lng === null) continue;
    out.push({
''',
'''    if (v.category_id === null || v.lat === null || v.lng === null) continue;
    const price = minPrice.get(v.id) ?? null;
    const comparable = price === null ? null : price.currency === null || compare.currency === null ? price.minor : convertMinor(price.minor, price.currency, compare.currency, compare.rates);
    out.push({
''')

p.replace_once('packages/discovery/src/rows.ts',
'''      online: v.online, published: v.published, approved: v.approved, verified: v.verified === true, founding: v.founding_at != null,
      ratingAverage: rating.get(v.id)?.rating_average ?? null, reviewCount: rating.get(v.id)?.review_count ?? 0, minPriceMinor: minPrice.get(v.id) ?? null, kinds: kinds.has(v.id) ? [...(kinds.get(v.id) ?? [])] : ['service'], schedule: v.schedule,
      photoPath: v.profile_photo_path ?? null, boostPercent: boosted.has(v.id) ? boost.percent : 0,
''',
'''      online: v.online, published: v.published, approved: v.approved, verified: v.verified === true, founding: v.founding_at != null,
      ratingAverage: rating.get(v.id)?.rating_average ?? null, reviewCount: rating.get(v.id)?.review_count ?? 0, minPriceMinor: price?.minor ?? null, currency: price?.currency ?? null, comparePriceMinor: comparable, kinds: kinds.has(v.id) ? [...(kinds.get(v.id) ?? [])] : ['service'], schedule: v.schedule,
      photoPath: v.profile_photo_path ?? null, boostPercent: boosted.has(v.id) ? boost.percent : 0,
''')

p.replace_once('packages/discovery/src/search.ts',
'''  reviewCount: number;
  minPriceMinor: number | null;
  kinds: ReadonlyArray<'service' | 'product'>;
''',
'''  reviewCount: number;
  /** The lowest price, in the shop's own currency. */
  minPriceMinor: number | null;
  currency?: string | null;
  /** The same price in the viewer's currency, for Lowest price and the price filter only. Null when it is unknown (no exchange rate). Missing means the same as minPriceMinor. */
  comparePriceMinor?: number | null;
  kinds: ReadonlyArray<'service' | 'product'>;
''')

p.replace_once('packages/discovery/src/search.ts',
'''
const inBounds = (p: GeoPoint, b: Bounds): boolean => p.lat <= b.north && p.lat >= b.south && p.lng <= b.east && p.lng >= b.west;
''',
'''
/** The price shops are compared by, in the viewer's currency. */
export const comparePrice = (v: Pick<VendorListing, 'minPriceMinor' | 'comparePriceMinor'>): number | null => (v.comparePriceMinor === undefined ? v.minPriceMinor : v.comparePriceMinor);

const inBounds = (p: GeoPoint, b: Bounds): boolean => p.lat <= b.north && p.lat >= b.south && p.lng <= b.east && p.lng >= b.west;
''')

p.replace_once('packages/discovery/src/search.ts',
'''  }
  if (f.kind && !v.kinds.includes(f.kind)) return null;
  if (f.priceMinMinor !== undefined && (v.minPriceMinor === null || v.minPriceMinor < f.priceMinMinor)) return null;
  if (f.priceMaxMinor !== undefined && (v.minPriceMinor === null || v.minPriceMinor > f.priceMaxMinor)) return null;
  return { ...v, distanceM };
''',
'''  }
  const price = comparePrice(v);
  if (f.kind && !v.kinds.includes(f.kind)) return null;
  if (f.priceMinMinor !== undefined && (price === null || price < f.priceMinMinor)) return null;
  if (f.priceMaxMinor !== undefined && (price === null || price > f.priceMaxMinor)) return null;
  return { ...v, distanceM };
''')

p.replace_once('packages/discovery/src/search.ts',
'''  }
  const pa = a.minPriceMinor ?? Number.POSITIVE_INFINITY;
  const pb = b.minPriceMinor ?? Number.POSITIVE_INFINITY;
  return pa - pb || tie;
''',
'''  }
  const pa = comparePrice(a) ?? Number.POSITIVE_INFINITY;
  const pb = comparePrice(b) ?? Number.POSITIVE_INFINITY;
  return pa - pb || tie;
''')

p.replace_once('packages/i18n/src/messages/en.ts',
'''  'vc.loc.online': 'Online',
  'vc.priceFormat': 'Enter the price as a number, for example 350',
''',
'''  'vc.loc.online': 'Online',
  'vc.needsPrice': 'Hidden. The shop currency changed: type the new price in {{currency}}. The old price was {{amount}}.',
  'v.about': 'about {{amount}}',
  'dlv.title': 'Delivery fee',
  'dlv.help': 'What a customer pays when you deliver. Pickup, and visits where you go to the customer, have no delivery fee.',
  'dlv.fixed': 'Fixed fee',
  'dlv.distance': 'By distance',
  'dlv.fee': 'Fixed fee ({{currency}})',
  'dlv.start': 'Starting price ({{currency}})',
  'dlv.perKm': 'Price per km ({{currency}})',
  'dlv.perKm.help': 'Measured in a straight line from your shop. A km that is started counts as a whole km.',
  'dlv.freeOver': 'Free delivery over ({{currency}}, optional)',
  'dlv.limit': 'Delivery distance limit (km, optional)',
  'dlv.min': 'Minimum order ({{currency}}, optional)',
  'dlv.save': 'Save delivery fee',
  'dlv.saved': 'Saved.',
  'dlv.retype': 'Your shop currency changed. Customers cannot choose delivery until you type the new amounts.',
  'dlv.notSet': 'Not set yet: delivery is free.',
  'dlv.fact.free': 'Free delivery',
  'dlv.fact.fixed': 'Delivery fee {{amount}}',
  'dlv.fact.distance': 'Delivery fee {{start}} + {{km}} per km',
  'dlv.fact.freeOver': 'Free delivery over {{amount}}',
  'dlv.fact.limit': 'Delivers up to {{km}} km',
  'dlv.fact.min': 'Minimum order {{amount}}',
  'dlv.belowMin': 'The minimum order for delivery is {{amount}}.',
  'dlv.err.limit': 'Type the distance in km, up to 200.',
  'order.deliveryFee': 'Delivery fee',
  'opt.title': 'Options',
  'opt.help': 'For example Size (pick one) or Extras (pick several). Each choice can have its own extra price.',
  'opt.addGroup': 'Add option group',
  'opt.removeGroup': 'Remove option group',
  'opt.group': 'Option name (for example Size)',
  'opt.one': 'Pick one',
  'opt.several': 'Pick several',
  'opt.choice': 'Choice {{n}}',
  'opt.extra': 'Extra price ({{currency}}, optional)',
  'opt.available': 'Available',
  'opt.addChoice': 'Add choice',
  'opt.removeChoice': 'Remove choice',
  'opt.choose': 'Choose options',
  'opt.add': 'Add to order',
  'opt.err.groupName': 'Give every option group a name.',
  'opt.err.choiceName': 'Give every choice a name.',
  'opt.err.choices': 'An option group needs at least one choice.',
  'opt.err.oneAvailable': 'A Pick one group needs a choice that is available.',
  'err.dlvLocation': 'Share your location to see the delivery fee.',
  'err.dlvTooFar': 'You are outside the delivery distance of this shop.',
  'err.dlvMin': 'The minimum order for delivery is not reached.',
  'err.dlvUnavailable': 'This shop does not deliver right now. Choose another way.',
  'err.dlvChanged': 'The delivery fee changed. Check it and place the order again.',
  'err.shopLocationFirst': 'Set your shop location first (Shop profile).',
  'err.optionsChanged': 'The options of an item changed. Choose them again.',
  'cur.title': 'Shop currency',
  'cur.help': 'All your prices, coupons and fees are in this currency. Past orders keep the currency they were placed in.',
  'cur.locked': 'Set by your franchise',
  'cur.ask': 'Change to {{currency}}?',
  'cur.ask.help': 'Prices are not converted. Your items are hidden until you type each new price.',
  'cur.change': 'Change currency',
  'cur.changed': 'Saved. Now open Services and Products and type each new price.',
  'err.priceCurrency': 'Type the price again in your shop currency.',
  'err.currencyNotOffered': 'This currency is not offered here.',
  'err.setByFranchise': 'Your franchise sets this.',
  'err.answerWaiting': 'A customer is still looking at your price. Try again in a few minutes.',
  'err.couponCurrency': 'This coupon is in another currency. Make a new one.',
  'vc.priceFormat': 'Enter the price as a number, for example 350',
''')

p.replace_once('packages/i18n/src/messages/th.ts',
'''  'vc.loc.online': 'ออนไลน์',
  'vc.priceFormat': 'กรอกราคาเป็นตัวเลข เช่น 350',
''',
'''  'vc.loc.online': 'ออนไลน์',
  'vc.needsPrice': 'ซ่อนอยู่ สกุลเงินของร้านเปลี่ยนแล้ว กรุณากรอกราคาใหม่เป็น {{currency}} ราคาเดิมคือ {{amount}}',
  'v.about': 'ประมาณ {{amount}}',
  'dlv.title': 'ค่าจัดส่ง',
  'dlv.help': 'จำนวนที่ลูกค้าจ่ายเมื่อคุณจัดส่ง การรับเองและงานที่คุณไปหาลูกค้าไม่มีค่าจัดส่ง',
  'dlv.fixed': 'ราคาเดียว',
  'dlv.distance': 'ตามระยะทาง',
  'dlv.fee': 'ค่าจัดส่งราคาเดียว ({{currency}})',
  'dlv.start': 'ราคาเริ่มต้น ({{currency}})',
  'dlv.perKm': 'ราคาต่อกิโลเมตร ({{currency}})',
  'dlv.perKm.help': 'วัดเป็นเส้นตรงจากร้านของคุณ เศษของกิโลเมตรนับเป็นหนึ่งกิโลเมตร',
  'dlv.freeOver': 'ส่งฟรีเมื่อสั่งครบ ({{currency}} ไม่บังคับ)',
  'dlv.limit': 'ระยะจัดส่งไกลสุด (กม. ไม่บังคับ)',
  'dlv.min': 'ยอดสั่งขั้นต่ำ ({{currency}} ไม่บังคับ)',
  'dlv.save': 'บันทึกค่าจัดส่ง',
  'dlv.saved': 'บันทึกแล้ว',
  'dlv.retype': 'สกุลเงินของร้านเปลี่ยนแล้ว ลูกค้าจะเลือกจัดส่งไม่ได้จนกว่าคุณจะกรอกจำนวนใหม่',
  'dlv.notSet': 'ยังไม่ได้ตั้งค่า ตอนนี้จัดส่งฟรี',
  'dlv.fact.free': 'จัดส่งฟรี',
  'dlv.fact.fixed': 'ค่าจัดส่ง {{amount}}',
  'dlv.fact.distance': 'ค่าจัดส่ง {{start}} + {{km}} ต่อ กม.',
  'dlv.fact.freeOver': 'ส่งฟรีเมื่อสั่งครบ {{amount}}',
  'dlv.fact.limit': 'จัดส่งไม่เกิน {{km}} กม.',
  'dlv.fact.min': 'ยอดสั่งขั้นต่ำ {{amount}}',
  'dlv.belowMin': 'ยอดสั่งขั้นต่ำสำหรับจัดส่งคือ {{amount}}',
  'dlv.err.limit': 'กรอกระยะทางเป็นกิโลเมตร ไม่เกิน 200',
  'order.deliveryFee': 'ค่าจัดส่ง',
  'opt.title': 'ตัวเลือก',
  'opt.help': 'เช่น ขนาด (เลือกหนึ่งอย่าง) หรือ เพิ่มเติม (เลือกได้หลายอย่าง) แต่ละตัวเลือกมีราคาเพิ่มของตัวเองได้',
  'opt.addGroup': 'เพิ่มกลุ่มตัวเลือก',
  'opt.removeGroup': 'ลบกลุ่มตัวเลือก',
  'opt.group': 'ชื่อตัวเลือก (เช่น ขนาด)',
  'opt.one': 'เลือกหนึ่งอย่าง',
  'opt.several': 'เลือกได้หลายอย่าง',
  'opt.choice': 'ตัวเลือกที่ {{n}}',
  'opt.extra': 'ราคาเพิ่ม ({{currency}} ไม่บังคับ)',
  'opt.available': 'มีให้เลือก',
  'opt.addChoice': 'เพิ่มตัวเลือก',
  'opt.removeChoice': 'ลบตัวเลือก',
  'opt.choose': 'เลือกตัวเลือก',
  'opt.add': 'เพิ่มลงคำสั่งซื้อ',
  'opt.err.groupName': 'ตั้งชื่อกลุ่มตัวเลือกทุกกลุ่ม',
  'opt.err.choiceName': 'ตั้งชื่อตัวเลือกทุกข้อ',
  'opt.err.choices': 'กลุ่มตัวเลือกต้องมีอย่างน้อยหนึ่งข้อ',
  'opt.err.oneAvailable': 'กลุ่มที่เลือกหนึ่งอย่างต้องมีตัวเลือกที่มีให้เลือก',
  'err.dlvLocation': 'แชร์ตำแหน่งของคุณเพื่อดูค่าจัดส่ง',
  'err.dlvTooFar': 'คุณอยู่นอกระยะจัดส่งของร้านนี้',
  'err.dlvMin': 'ยังไม่ถึงยอดสั่งขั้นต่ำสำหรับจัดส่ง',
  'err.dlvUnavailable': 'ตอนนี้ร้านนี้ไม่จัดส่ง กรุณาเลือกวิธีอื่น',
  'err.dlvChanged': 'ค่าจัดส่งเปลี่ยนแล้ว กรุณาตรวจสอบและสั่งอีกครั้ง',
  'err.shopLocationFirst': 'ตั้งตำแหน่งร้านก่อน (โปรไฟล์ร้าน)',
  'err.optionsChanged': 'ตัวเลือกของรายการเปลี่ยนไป กรุณาเลือกใหม่',
  'cur.title': 'สกุลเงินของร้าน',
  'cur.help': 'ราคา คูปอง และค่าธรรมเนียมทั้งหมดของคุณใช้สกุลเงินนี้ คำสั่งซื้อเดิมยังใช้สกุลเงินตอนที่สั่ง',
  'cur.locked': 'แฟรนไชส์ของคุณเป็นผู้กำหนด',
  'cur.ask': 'เปลี่ยนเป็น {{currency}} ไหม',
  'cur.ask.help': 'ระบบไม่แปลงราคาให้ รายการของคุณจะถูกซ่อนจนกว่าคุณจะกรอกราคาใหม่ทีละรายการ',
  'cur.change': 'เปลี่ยนสกุลเงิน',
  'cur.changed': 'บันทึกแล้ว เปิดหน้าบริการและสินค้าเพื่อกรอกราคาใหม่',
  'err.priceCurrency': 'กรุณากรอกราคาอีกครั้งเป็นสกุลเงินของร้าน',
  'err.currencyNotOffered': 'ไม่มีสกุลเงินนี้ให้เลือกที่นี่',
  'err.setByFranchise': 'แฟรนไชส์ของคุณเป็นผู้กำหนดเรื่องนี้',
  'err.answerWaiting': 'ลูกค้ากำลังดูราคาของคุณอยู่ กรุณาลองใหม่ในอีกไม่กี่นาที',
  'err.couponCurrency': 'คูปองนี้เป็นสกุลเงินอื่น กรุณาสร้างคูปองใหม่',
  'vc.priceFormat': 'กรอกราคาเป็นตัวเลข เช่น 350',
''')

p.replace_once('packages/supabase/src/earnings.test.ts',
'''};
const t = { jobs: 1, amount_minor: 100 };

''',
'''};
const t = { jobs: 1, amounts: [{ currency: 'THB', amount_minor: 100 }] };

''')

p.replace_once('packages/supabase/src/earnings.test.ts',
'''  it('asks for the days and reads the numbers', async () => {
    const { client, spy } = rpcClient({ today: t, week: t, month: t, total: t, cancelled_month: 0, pro: true, visits_month: 3, days: [], best_sellers: [] });
    const r = await createEarningsApi(client).earnings(7);
''',
'''  it('asks for the days and reads the numbers', async () => {
    const { client, spy } = rpcClient({ today: t, week: t, month: t, total: t, cancelled_month: 0, currency: 'THB', pro: true, visits_month: 3, days: [], best_sellers: [] });
    const r = await createEarningsApi(client).earnings(7);
''')

p.replace_once('packages/supabase/src/earnings.test.ts',
'''  it('reads customers and sends reminders', async () => {
    const row = { customer_id: ID, name: 'Ann', jobs: 2, spent_minor: 900, last_order_at: '2026-01-01T00:00:00Z', last_reminder_at: null, can_remind: true };
    const { client, spy } = rpcClient([row]);
''',
'''  it('reads customers and sends reminders', async () => {
    const row = { customer_id: ID, name: 'Ann', jobs: 2, spent: [{ currency: 'THB', amount_minor: 900 }], last_order_at: '2026-01-01T00:00:00Z', last_reminder_at: null, can_remind: true };
    const { client, spy } = rpcClient([row]);
''')

p.replace_once('packages/supabase/src/hooks.ts',
'''import { createShopFrontApi, type ShopFrontApi } from './shopfront';
import { createVerificationApi, type VerificationApi } from './verification';
''',
'''import { createShopFrontApi, type ShopFrontApi } from './shopfront';
import { createDeliveryApi, type DeliveryApi } from './delivery';
import { createVerificationApi, type VerificationApi } from './verification';
''')

p.replace_once('packages/supabase/src/hooks.ts',
'''
export type Apis = { orders: OrdersApi; chat: ChatApi; shop: ShopApi; requests: RequestsApi; photos: PhotosApi; tracking: TrackingApi; reviews: ReviewsApi; platform: PlatformApi; trust: TrustApi; shopFront: ShopFrontApi; rewards: RewardsApi; vouchers: VouchersApi; appearance: AppearanceApi; affiliate: AffiliateApi; account: AccountApi; campaigns: CampaignApi; verification: VerificationApi; earnings: EarningsApi; alerts: AlertsApi; beta: BetaApi; billing: BillingApi; translate: TranslateApi; team: TeamApi };

''',
'''
export type Apis = { orders: OrdersApi; chat: ChatApi; shop: ShopApi; requests: RequestsApi; photos: PhotosApi; tracking: TrackingApi; reviews: ReviewsApi; platform: PlatformApi; trust: TrustApi; shopFront: ShopFrontApi; delivery: DeliveryApi; rewards: RewardsApi; vouchers: VouchersApi; appearance: AppearanceApi; affiliate: AffiliateApi; account: AccountApi; campaigns: CampaignApi; verification: VerificationApi; earnings: EarningsApi; alerts: AlertsApi; beta: BetaApi; billing: BillingApi; translate: TranslateApi; team: TeamApi };

''')

p.replace_once('packages/supabase/src/hooks.ts',
'''    userIdRef.current = getUserId();
    return useMemo(() => (client ? { orders: createOrdersApi(client), chat: createChatApi(client), shop: createShopApi(client), requests: createRequestsApi(client), photos: createPhotosApi(client), tracking: createTrackingApi(client), reviews: createReviewsApi(client), platform: createPlatformApi(client), trust: createTrustApi(client), shopFront: createShopFrontApi(client), rewards: createRewardsApi(client), vouchers: createVouchersApi(client, () => userIdRef.current), appearance: createAppearanceApi(client), affiliate: createAffiliateApi(client), account: createAccountApi(client, () => userIdRef.current), campaigns: createCampaignApi(client), verification: createVerificationApi(client), earnings: createEarningsApi(client), alerts: createAlertsApi(client), beta: createBetaApi(client, () => userIdRef.current), billing: createBillingApi(client), translate: createTranslateApi(client), team: createTeamApi(client) } : null), [client]);
  };
''',
'''    userIdRef.current = getUserId();
    return useMemo(() => (client ? { orders: createOrdersApi(client), chat: createChatApi(client), shop: createShopApi(client), requests: createRequestsApi(client), photos: createPhotosApi(client), tracking: createTrackingApi(client), reviews: createReviewsApi(client), platform: createPlatformApi(client), trust: createTrustApi(client), shopFront: createShopFrontApi(client), delivery: createDeliveryApi(client), rewards: createRewardsApi(client), vouchers: createVouchersApi(client, () => userIdRef.current), appearance: createAppearanceApi(client), affiliate: createAffiliateApi(client), account: createAccountApi(client, () => userIdRef.current), campaigns: createCampaignApi(client), verification: createVerificationApi(client), earnings: createEarningsApi(client), alerts: createAlertsApi(client), beta: createBetaApi(client, () => userIdRef.current), billing: createBillingApi(client), translate: createTranslateApi(client), team: createTeamApi(client) } : null), [client]);
  };
''')

p.replace_once('packages/supabase/src/index.ts',
'''export * from './shopfront';
export * from './rewards';
''',
'''export * from './shopfront';
export * from './delivery';
export * from './rewards';
''')

p.replace_once('packages/supabase/src/requests.ts',
'''  async getRequest(id: string): Promise<ApiResult<RequestView | null>> {
    const { data, error } = await client.from('service_requests').select('id, category_id, note, budget_minor, payment_method, status, order_id, created_at, expires_at').eq('id', id).maybeSingle();
    if (error) return failed(error);
''',
'''  async getRequest(id: string): Promise<ApiResult<RequestView | null>> {
    const { data, error } = await client.from('service_requests').select('id, category_id, note, budget_minor, currency, payment_method, status, order_id, created_at, expires_at').eq('id', id).maybeSingle();
    if (error) return failed(error);
''')

p.replace_once('packages/supabase/src/requests.ts',
'''  async listMyRequests(customerId: string): Promise<ApiResult<RequestView[]>> {
    const { data, error } = await client.from('service_requests').select('id, category_id, note, budget_minor, payment_method, status, order_id, created_at, expires_at').eq('customer_id', customerId).order('created_at', { ascending: false }).limit(50);
    if (error) return failed(error);
''',
'''  async listMyRequests(customerId: string): Promise<ApiResult<RequestView[]>> {
    const { data, error } = await client.from('service_requests').select('id, category_id, note, budget_minor, currency, payment_method, status, order_id, created_at, expires_at').eq('customer_id', customerId).order('created_at', { ascending: false }).limit(50);
    if (error) return failed(error);
''')

p.replace_once('packages/supabase/src/shop.test.ts',
'''  it('loads items with type and stock, leaving out removed ones', async () => {
    const { client, spy } = fake([{ data: [{ id: uid(2), type: 'product', title: 'Soap', price_minor: 900, price_is_from: false, duration_minutes: null, service_location: 'vendor_delivers', payment_methods: ['cash'], active: true, stock: 7 }] }]);
    const r = await createShopApi(client).loadOffers(uid(1));
''',
'''  it('loads items with type and stock, leaving out removed ones', async () => {
    const { client, spy } = fake([{ data: [{ id: uid(2), type: 'product', title: 'Soap', price_minor: 900, currency: 'THB', price_is_from: false, duration_minutes: null, service_location: 'vendor_delivers', payment_methods: ['cash'], active: true, stock: 7 }] }]);
    const r = await createShopApi(client).loadOffers(uid(1));
''')

p.replace_once('packages/supabase/src/shop.test.ts',
'''    const vendor = { shop_name: 'Saved', category_id: CAT, lat: 13.7, lng: 100.5, schedule: [{ weekday: 2, start: '08:00', end: '12:00' }], approval_status: 'pending', online: false, profile_photo_path: `${uid(1)}/p.jpg` };
    const offers = [{ id: uid(2), title: 'Fix', price_minor: 1000, price_is_from: true, duration_minutes: null, service_location: 'either', payment_methods: ['cash', 'promptpay'], active: false }];
    const { client } = fake([{ data: vendor }, { data: offers }]);
''',
'''    const vendor = { shop_name: 'Saved', category_id: CAT, lat: 13.7, lng: 100.5, schedule: [{ weekday: 2, start: '08:00', end: '12:00' }], approval_status: 'pending', online: false, profile_photo_path: `${uid(1)}/p.jpg` };
    const offers = [{ id: uid(2), title: 'Fix', price_minor: 1000, currency: 'THB', price_is_from: true, duration_minutes: null, service_location: 'either', payment_methods: ['cash', 'promptpay'], active: false }];
    const { client } = fake([{ data: vendor }, { data: offers }]);
''')

p.replace_once('packages/supabase/src/shop.ts',
'''import { z } from 'zod';
import { isUuid, nameFrom, PaymentMethodSchema, ServiceLocationSchema, toItemType, type CategoryInfo } from '@lelelolo/types';
import { createContentTextsApi } from './contentTexts';
''',
'''import { z } from 'zod';
import { isUuid, nameFrom, OPTION_COLUMNS, optionsPayload, OptionRowsSchema, PaymentMethodSchema, ServiceLocationSchema, toItemType, toOptionGroups, type CategoryInfo } from '@lelelolo/types';
import { createContentTextsApi } from './contentTexts';
''')

p.replace_once('packages/supabase/src/shop.ts',
'''const OfferRow = z.object({
  id: z.string().uuid(), type: z.string().optional(), stock: z.number().int().nullable().optional(), title: z.string(), price_minor: z.number().int(), discount_price_minor: z.number().int().nullable().optional(), discount_ends_on: z.string().nullable().optional(), price_is_from: z.boolean(), duration_minutes: z.number().int().nullable(),
  service_location: ServiceLocationSchema, payment_methods: z.array(PaymentMethodSchema), active: z.boolean(), photo_path: z.string().nullable().optional(),
});
const CategoryRow = z.object({ id: z.string().uuid(), name: z.string(), instant_request: z.boolean() });
const OFFER_COLUMNS = 'id, type, title, price_minor, discount_price_minor, discount_ends_on, price_is_from, duration_minutes, service_location, payment_methods, active, stock, photo_path';
const toOfferDraft = (x: z.infer<typeof OfferRow>): OfferDraft => ({
  id: x.id, type: toItemType(x.type), title: x.title, priceMinor: x.price_minor, discountPriceMinor: x.discount_price_minor ?? null, discountEndsOn: x.discount_ends_on ?? null, priceIsFrom: x.price_is_from, durationMinutes: x.duration_minutes ?? undefined,
  serviceLocation: x.service_location, paymentMethods: x.payment_methods, active: x.active, stock: x.stock ?? null, photoPath: x.photo_path ?? null,
});
''',
'''const OfferRow = z.object({
  id: z.string().uuid(), type: z.string().optional(), stock: z.number().int().nullable().optional(), title: z.string(), price_minor: z.number().int(), currency: z.string().length(3), discount_price_minor: z.number().int().nullable().optional(), discount_ends_on: z.string().nullable().optional(), price_is_from: z.boolean(), duration_minutes: z.number().int().nullable(),
  service_location: ServiceLocationSchema, payment_methods: z.array(PaymentMethodSchema), active: z.boolean(), photo_path: z.string().nullable().optional(), offer_option_groups: OptionRowsSchema.optional(),
});
const CategoryRow = z.object({ id: z.string().uuid(), name: z.string(), instant_request: z.boolean() });
const OFFER_COLUMNS = 'id, type, title, price_minor, currency, discount_price_minor, discount_ends_on, price_is_from, duration_minutes, service_location, payment_methods, active, stock, photo_path, ' + OPTION_COLUMNS;
const toOfferDraft = (x: z.infer<typeof OfferRow>): OfferDraft => ({
  id: x.id, type: toItemType(x.type), title: x.title, priceMinor: x.price_minor, currency: x.currency, discountPriceMinor: x.discount_price_minor ?? null, discountEndsOn: x.discount_ends_on ?? null, priceIsFrom: x.price_is_from, durationMinutes: x.duration_minutes ?? undefined,
  serviceLocation: x.service_location, paymentMethods: x.payment_methods, active: x.active, stock: x.stock ?? null, photoPath: x.photo_path ?? null, options: x.offer_option_groups === undefined ? undefined : toOptionGroups(x.offer_option_groups),
});
''')

p.replace_once('packages/supabase/src/shop.ts',
'''export const offerPayload = (o: OfferDraft, before?: OfferDraft) => ({
  id: o.id ?? null, type: o.type, title: o.title, priceMinor: o.priceMinor, discountPriceMinor: o.discountPriceMinor ?? null, discountEndsOn: o.discountEndsOn ?? null, priceIsFrom: o.priceIsFrom,
  durationMinutes: o.type === 'product' ? null : o.durationMinutes ?? null, serviceLocation: o.serviceLocation, paymentMethods: o.paymentMethods, active: o.active,
  ...(o.id === undefined || (o.stock ?? null) !== (before?.stock ?? null) ? { stock: o.stock ?? null } : {}),
});
''',
'''export const offerPayload = (o: OfferDraft, before?: OfferDraft) => ({
  id: o.id ?? null, type: o.type, title: o.title, priceMinor: o.priceMinor, currency: o.currency ?? null, discountPriceMinor: o.discountPriceMinor ?? null, discountEndsOn: o.discountEndsOn ?? null, priceIsFrom: o.priceIsFrom,
  durationMinutes: o.type === 'product' ? null : o.durationMinutes ?? null, serviceLocation: o.serviceLocation, paymentMethods: o.paymentMethods, active: o.active,
  ...(o.id === undefined || (o.stock ?? null) !== (before?.stock ?? null) ? { stock: o.stock ?? null } : {}),
  ...(o.options === undefined ? {} : { options: optionsPayload(o.options) }),
});
''')

p.replace_once('packages/supabase/src/shop.ts',
'''
export type ShopStatus = { approval: ApprovalState; online: boolean };
''',
'''
export type ShopCurrency = { currency: string; mayChange: boolean; offered: readonly string[] };
export type ShopStatus = { approval: ApprovalState; online: boolean };
''')

p.replace_once('packages/supabase/src/shop.ts',
'''
  /** Tells the server this vendor is still around, so they are not set offline for being idle. */
''',
'''
  /** The shop's currency, the ones the vendor may pick from, and whether the franchise lets them change it. Null when this account has no shop yet. */
  async shopCurrency(): Promise<ApiResult<ShopCurrency | null>> {
    const { data, error } = await client.rpc('my_shop_currency');
    if (error) return failed(error);
    if (data === null) return ok(null);
    const row = z.object({ currency: z.string().length(3), may_change: z.boolean(), offered: z.array(z.string().length(3)) }).safeParse(data);
    return row.success ? ok({ currency: row.data.currency, mayChange: row.data.may_change, offered: row.data.offered }) : unexpected();
  },
  /** Prices are never converted: every item is hidden until its new price is saved. */
  async setShopCurrency(currency: string): Promise<ApiResult<null>> {
    const { error } = await client.rpc('set_shop_currency', { p_currency: currency });
    return error ? failed(error) : ok(null);
  },

  /** Tells the server this vendor is still around, so they are not set offline for being idle. */
''')

p.replace_once('packages/supabase/src/shopfront.test.ts',
'''    const api = createShopFrontApi(client);
    await api.saveCoupon(null, { code: ' save10 ', kind: 'percent', value: '10', minTotalMajor: '300', maxUses: '5' });
    expect(spy).toHaveBeenCalledWith('rpc', 'save_coupon', { p_id: null, p_code: 'save10', p_percent: 10, p_amount: null, p_min: 30000, p_max_uses: 5, p_expires: null, p_active: true });
    await api.saveCoupon(null, { code: 'FLAT', kind: 'amount', value: '50', minTotalMajor: '', maxUses: '' }, false);
    expect(spy).toHaveBeenLastCalledWith('rpc', 'save_coupon', { p_id: null, p_code: 'FLAT', p_percent: null, p_amount: 5000, p_min: 0, p_max_uses: null, p_expires: null, p_active: false });
  });
''',
'''    const api = createShopFrontApi(client);
    await api.saveCoupon(null, { code: ' save10 ', kind: 'percent', value: '10', minTotalMajor: '300', maxUses: '5' }, 'THB');
    expect(spy).toHaveBeenCalledWith('rpc', 'save_coupon', { p_id: null, p_code: 'save10', p_percent: 10, p_amount: null, p_min: 30000, p_max_uses: 5, p_expires: null, p_active: true });
    await api.saveCoupon(null, { code: 'FLAT', kind: 'amount', value: '50', minTotalMajor: '', maxUses: '' }, 'THB', false);
    expect(spy).toHaveBeenLastCalledWith('rpc', 'save_coupon', { p_id: null, p_code: 'FLAT', p_percent: null, p_amount: 5000, p_min: 0, p_max_uses: null, p_expires: null, p_active: false });
  });
  it('an amount coupon uses the decimals of the shop currency', async () => {
    const { client, spy } = fake({});
    await createShopFrontApi(client).saveCoupon(null, { code: 'YEN', kind: 'amount', value: '500', minTotalMajor: '3000', maxUses: '' }, 'JPY');
    expect(spy).toHaveBeenCalledWith('rpc', 'save_coupon', expect.objectContaining({ p_amount: 500, p_min: 3000 }));
  });
''')

p.replace_once('packages/supabase/src/shopfront.test.ts',
'''    const api = createShopFrontApi(client);
    expect((await api.saveCoupon(null, { code: 'x', kind: 'percent', value: '10', minTotalMajor: '', maxUses: '' })).ok).toBe(false);
    expect((await api.saveSection(null, '   ', 0)).ok).toBe(false);
''',
'''    const api = createShopFrontApi(client);
    expect((await api.saveCoupon(null, { code: 'x', kind: 'percent', value: '10', minTotalMajor: '', maxUses: '' }, 'THB')).ok).toBe(false);
    expect((await api.saveSection(null, '   ', 0)).ok).toBe(false);
''')

p.replace_once('packages/supabase/src/shopfront.ts',
'''import { getContentLanguage, translate } from '@lelelolo/i18n';
import { majorToMinor } from '@lelelolo/types';
import { MAX_PHOTO_BYTES, readWithFetch, type ReadFile } from './photos';
''',
'''import { getContentLanguage, translate } from '@lelelolo/i18n';
import { majorToMinor, OPTION_COLUMNS } from '@lelelolo/types';
import { MAX_PHOTO_BYTES, readWithFetch, type ReadFile } from './photos';
''')

p.replace_once('packages/supabase/src/shopfront.ts',
'''
const OFFER_COLUMNS = 'id, type, title, price_minor, discount_price_minor, discount_ends_on, duration_minutes, section_id, stock, available, photo_path';

''',
'''
const OFFER_COLUMNS = 'id, type, title, price_minor, currency, discount_price_minor, discount_ends_on, duration_minutes, section_id, stock, available, photo_path, ' + OPTION_COLUMNS;

''')

p.replace_once('packages/supabase/src/shopfront.ts',
'''    async listCoupons(): Promise<ApiResult<CouponView[]>> {
      const { data, error } = await client.from('vendor_coupons').select('id, code, percent_off, amount_off_minor, min_total_minor, max_uses, used_count, expires_at, active').order('created_at', { ascending: false });
      if (error) return failed(error);
''',
'''    async listCoupons(): Promise<ApiResult<CouponView[]>> {
      const { data, error } = await client.from('vendor_coupons').select('id, code, percent_off, amount_off_minor, currency, min_total_minor, max_uses, used_count, expires_at, active').order('created_at', { ascending: false });
      if (error) return failed(error);
''')

p.replace_once('packages/supabase/src/shopfront.ts',
'''    },
    async saveCoupon(id: string | null, draft: CouponDraft, active = true): Promise<ApiResult<null>> {
      const problem = couponProblem(draft);
''',
'''    },
    async saveCoupon(id: string | null, draft: CouponDraft, currency: string | null, active = true): Promise<ApiResult<null>> {
      const problem = couponProblem(draft);
''')

p.replace_once('packages/supabase/src/shopfront.ts',
'''      return call('save_coupon', {
        p_id: id, p_code: draft.code.trim(), p_percent: draft.kind === 'percent' ? value : null, p_amount: draft.kind === 'amount' ? majorToMinor(value) : null,
        p_min: draft.minTotalMajor.trim() === '' ? 0 : majorToMinor(Number(draft.minTotalMajor)), p_max_uses: draft.maxUses.trim() === '' ? null : Number(draft.maxUses),
        p_expires: null, p_active: active,
''',
'''      return call('save_coupon', {
        p_id: id, p_code: draft.code.trim(), p_percent: draft.kind === 'percent' ? value : null, p_amount: draft.kind === 'amount' ? majorToMinor(value, currency) : null,
        p_min: draft.minTotalMajor.trim() === '' ? 0 : majorToMinor(Number(draft.minTotalMajor), currency), p_max_uses: draft.maxUses.trim() === '' ? null : Number(draft.maxUses),
        p_expires: null, p_active: active,
''')

p.replace_once('packages/types/src/booking.test.ts',
'''    const args = placeOrderRpcArgs(input);
    expect(args).toEqual({ p_vendor: vendorId, p_items: [{ offer_id: offerId, quantity: 2 }], p_start: '2026-12-11T03:00:00.000Z', p_payment: 'promptpay', p_lat: null, p_lng: null, p_fulfilment: 'at_my_place', p_coupon: null });
    expect(JSON.stringify(args)).not.toMatch(/price/i);
''',
'''    const args = placeOrderRpcArgs(input);
    expect(args).toEqual({ p_vendor: vendorId, p_items: [{ offer_id: offerId, quantity: 2 }], p_start: '2026-12-11T03:00:00.000Z', p_payment: 'promptpay', p_delivery_fee: 0, p_lat: null, p_lng: null, p_fulfilment: 'at_my_place', p_coupon: null });
    expect(JSON.stringify(args)).not.toMatch(/price/i);
''')

p.replace_once('packages/types/src/booking.ts',
'''  vendorId: z.string().uuid(),
  items: z.array(z.object({ offerId: z.string().uuid(), quantity: z.number().int().min(1).max(99) })).min(1, 'validation.chooseOne').max(20),
  startMs: z.number().int().positive().nullable(),
''',
'''  vendorId: z.string().uuid(),
  items: z.array(z.object({ offerId: z.string().uuid(), quantity: z.number().int().min(1).max(99), choiceIds: z.array(z.string().uuid()).max(100).default([]) })).min(1, 'validation.chooseOne').max(20),
  startMs: z.number().int().positive().nullable(),
''')

p.replace_once('packages/types/src/booking.ts',
'''  coupon: z.string().trim().max(16).nullable().default(null),
});
''',
'''  coupon: z.string().trim().max(16).nullable().default(null),
  /** The delivery fee the customer saw. The server works it out again and refuses the order when it is not the same. */
  deliveryFeeMinor: z.number().int().nonnegative().default(0),
});
''')

p.replace_once('packages/types/src/booking.ts',
'''  p_vendor: input.vendorId,
  p_items: input.items.map((i) => ({ offer_id: i.offerId, quantity: i.quantity })),
  p_start: input.startMs === null ? null : new Date(input.startMs).toISOString(),
''',
'''  p_vendor: input.vendorId,
  p_items: input.items.map((i) => ({ offer_id: i.offerId, quantity: i.quantity, ...(i.choiceIds.length > 0 ? { choices: i.choiceIds } : {}) })),
  p_start: input.startMs === null ? null : new Date(input.startMs).toISOString(),
''')

p.replace_once('packages/types/src/booking.ts',
'''  p_fulfilment: input.fulfilment,
  p_coupon: input.coupon === null || input.coupon === '' ? null : input.coupon,
''',
'''  p_fulfilment: input.fulfilment,
  p_delivery_fee: input.deliveryFeeMinor,
  p_coupon: input.coupon === null || input.coupon === '' ? null : input.coupon,
''')

p.replace_once('packages/types/src/earnings.test.ts',
'''  it('reads the earnings row and the customer row', () => {
    const t = { jobs: 1, amount_minor: 100 };
    expect(EarningsRowSchema.safeParse({ today: t, week: t, month: t, total: t, cancelled_month: 0, pro: true, visits_month: 0, days: [], best_sellers: [] }).success).toBe(true);
    expect(EarningsRowSchema.safeParse({ today: t }).success).toBe(false);
    expect(toCustomerView({ customer_id: 'c', name: 'Ann', jobs: 2, spent_minor: 500, last_order_at: '2026-01-02T00:00:00Z', last_reminder_at: null, can_remind: true }))
      .toEqual({ id: 'c', name: 'Ann', jobs: 2, spentMinor: 500, lastOrderMs: Date.parse('2026-01-02T00:00:00Z'), canRemind: true });
  });
''',
'''  it('reads the earnings row and the customer row', () => {
    const t = { jobs: 1, amounts: [{ currency: 'THB', amount_minor: 100 }] };
    expect(EarningsRowSchema.safeParse({ today: t, week: t, month: t, total: t, cancelled_month: 0, currency: 'THB', pro: true, visits_month: 0, days: [], best_sellers: [] }).success).toBe(true);
    expect(EarningsRowSchema.safeParse({ today: t }).success).toBe(false);
    expect(toCustomerView({ customer_id: 'c', name: 'Ann', jobs: 2, spent: [{ currency: 'THB', amount_minor: 500 }], last_order_at: '2026-01-02T00:00:00Z', last_reminder_at: null, can_remind: true }))
      .toEqual({ id: 'c', name: 'Ann', jobs: 2, spent: [{ currency: 'THB', amount_minor: 500 }], lastOrderMs: Date.parse('2026-01-02T00:00:00Z'), canRemind: true });
  });
''')

p.replace_once('packages/types/src/earnings.ts',
'''import { z } from 'zod';

/** Vendor earnings, customers and the Pro plan (Phase 22). Money is in minor units of the Country's currency. */
const TotalsSchema = z.object({ jobs: z.number().int(), amount_minor: z.number().int() });
export const EarningsRowSchema = z.object({
  today: TotalsSchema, week: TotalsSchema, month: TotalsSchema, total: TotalsSchema,
  cancelled_month: z.number().int(), pro: z.boolean(), visits_month: z.number().int(),
  days: z.array(z.object({ day: z.string(), jobs: z.number().int(), amount_minor: z.number().int(), visits: z.number().int() })),
  best_sellers: z.array(z.object({ title: z.string(), quantity: z.number().int(), amount_minor: z.number().int() })),
});
''',
'''import { z } from 'zod';
import { MoneyTotalsSchema, type MoneyTotals } from './money';

/** Vendor earnings, customers and the Pro plan (Phase 22). Money is in minor units, one total per currency; the daily chart is in the shop's currency. */
const TotalsSchema = z.object({ jobs: z.number().int(), amounts: MoneyTotalsSchema });
export const EarningsRowSchema = z.object({
  today: TotalsSchema, week: TotalsSchema, month: TotalsSchema, total: TotalsSchema,
  cancelled_month: z.number().int(), currency: z.string().length(3), pro: z.boolean(), visits_month: z.number().int(),
  days: z.array(z.object({ day: z.string(), jobs: z.number().int(), amount_minor: z.number().int(), visits: z.number().int() })),
  best_sellers: z.array(z.object({ title: z.string(), quantity: z.number().int(), amounts: MoneyTotalsSchema })),
});
''')

p.replace_once('packages/types/src/earnings.ts',
'''export const CustomerRowSchema = z.object({
  customer_id: z.string(), name: z.string(), jobs: z.number().int(), spent_minor: z.number().int(), last_order_at: z.string(),
  last_reminder_at: z.string().nullable(), can_remind: z.boolean(),
''',
'''export const CustomerRowSchema = z.object({
  customer_id: z.string(), name: z.string(), jobs: z.number().int(), spent: MoneyTotalsSchema, last_order_at: z.string(),
  last_reminder_at: z.string().nullable(), can_remind: z.boolean(),
''')

p.replace_once('packages/types/src/earnings.ts',
'''export type CustomerRow = z.infer<typeof CustomerRowSchema>;
export type CustomerView = { id: string; name: string; jobs: number; spentMinor: number; lastOrderMs: number; canRemind: boolean };
export const toCustomerView = (r: CustomerRow): CustomerView => ({ id: r.customer_id, name: r.name, jobs: r.jobs, spentMinor: r.spent_minor, lastOrderMs: Date.parse(r.last_order_at), canRemind: r.can_remind });

''',
'''export type CustomerRow = z.infer<typeof CustomerRowSchema>;
export type CustomerView = { id: string; name: string; jobs: number; spent: MoneyTotals; lastOrderMs: number; canRemind: boolean };
export const toCustomerView = (r: CustomerRow): CustomerView => ({ id: r.customer_id, name: r.name, jobs: r.jobs, spent: r.spent, lastOrderMs: Date.parse(r.last_order_at), canRemind: r.can_remind });

''')

p.replace_once('packages/types/src/index.ts',
'''export * from './offerPrice';
export * from './countrySettings';
''',
'''export * from './offerPrice';
export * from './delivery';
export * from './options';
export * from './countrySettings';
''')

p.replace_once('packages/types/src/money.ts',
'''import { activeCurrency } from './countrySettings';
''',
'''import { z } from 'zod';
import { activeCurrency } from './countrySettings';
''')

p.replace_once('packages/types/src/money.ts',
'''export const digitsFor = (currency?: string | null): number => { const code = currency ?? activeCurrency(); return code === null ? 2 : currencyDigits(code); };
/** The currency code for a field label, empty while the settings are not loaded. */
export const currencyLabel = (): string => activeCurrency() ?? '';

''',
'''export const digitsFor = (currency?: string | null): number => { const code = currency ?? activeCurrency(); return code === null ? 2 : currencyDigits(code); };
/** The currency code for a field label: the given one (a shop's or an order's), else the Country's; empty while the settings are not loaded. */
export const currencyLabel = (currency?: string | null): string => currency ?? activeCurrency() ?? '';

''')

p.replace_once('packages/types/src/money.ts',
'''  return Number.isSafeInteger(minor) ? minor : null;
};
''',
'''  return Number.isSafeInteger(minor) ? minor : null;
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
''')

p.replace_once('packages/types/src/orderView.ts',
'''  locked_price_minor: z.number().int(),
  approved_extras_minor: z.number().int(),
  payment_method: PaymentMethodSchema,
''',
'''  locked_price_minor: z.number().int(),
  // The currency the order was placed in; it never changes.
  currency: z.string().length(3).nullable().optional(),
  approved_extras_minor: z.number().int(),
  // Migration 0112: already inside locked_price_minor.
  delivery_fee_minor: z.number().int().optional(),
  payment_method: PaymentMethodSchema,
''')

p.replace_once('packages/types/src/orderView.ts',
'''  id: z.string().uuid(), order_id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), quantity: z.number().int(),
});
''',
'''  id: z.string().uuid(), order_id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), quantity: z.number().int(),
  choices: z.array(z.object({ title: z.string(), extra_minor: z.number().int() })).optional(), // what was picked that day (migration 0112)
});
''')

p.replace_once('packages/types/src/orderView.ts',
'''  lockedPriceMinor: number; approvedExtrasMinor: number; totalMinor: number;
  paymentMethod: z.infer<typeof PaymentMethodSchema>;
''',
'''  lockedPriceMinor: number; approvedExtrasMinor: number; totalMinor: number;
  /** The part of the locked price that is the delivery fee. */
  deliveryFeeMinor: number;
  /** The currency of every amount of this order. Null only for a row from an older database (then the Country's). */
  currency: string | null;
  paymentMethod: z.infer<typeof PaymentMethodSchema>;
''')

p.replace_once('packages/types/src/orderView.ts',
'''};
export type OrderItemView = { id: string; orderId: string; title: string; priceMinor: number; quantity: number };
export type ExtraView = { id: string; orderId: string; description: string; amountMinor: number; status: (typeof extraStatuses)[number]; createdAtMs: number };
''',
'''};
export type OrderItemView = { id: string; orderId: string; title: string; priceMinor: number; quantity: number; choices: string };
export type ExtraView = { id: string; orderId: string; description: string; amountMinor: number; status: (typeof extraStatuses)[number]; createdAtMs: number };
''')

p.replace_once('packages/types/src/orderView.ts',
'''  id: row.id, vendorId: row.vendor_id, customerId: row.customer_id, status: row.status,
  lockedPriceMinor: row.locked_price_minor, approvedExtrasMinor: row.approved_extras_minor,
  totalMinor: row.locked_price_minor + row.approved_extras_minor, paymentMethod: row.payment_method,
''',
'''  id: row.id, vendorId: row.vendor_id, customerId: row.customer_id, status: row.status,
  lockedPriceMinor: row.locked_price_minor, approvedExtrasMinor: row.approved_extras_minor, currency: row.currency ?? null, deliveryFeeMinor: row.delivery_fee_minor ?? 0,
  totalMinor: row.locked_price_minor + row.approved_extras_minor, paymentMethod: row.payment_method,
''')

p.replace_once('packages/types/src/orderView.ts',
'''});
export const toItemView = (row: z.infer<typeof OrderItemRowSchema>): OrderItemView => ({ id: row.id, orderId: row.order_id, title: row.title, priceMinor: row.price_minor, quantity: row.quantity });
export const toExtraView = (row: z.infer<typeof ExtraRowSchema>): ExtraView => ({ id: row.id, orderId: row.order_id, description: row.description, amountMinor: row.amount_minor, status: row.status, createdAtMs: ms(row.created_at) });
''',
'''});
export const toItemView = (row: z.infer<typeof OrderItemRowSchema>): OrderItemView => ({ id: row.id, orderId: row.order_id, title: row.title, priceMinor: row.price_minor, quantity: row.quantity, choices: (row.choices ?? []).map((c) => c.title).join(', ') });
export const toExtraView = (row: z.infer<typeof ExtraRowSchema>): ExtraView => ({ id: row.id, orderId: row.order_id, description: row.description, amountMinor: row.amount_minor, status: row.status, createdAtMs: ms(row.created_at) });
''')

p.replace_once('packages/types/src/orderView.ts',
'''    [/not in your area/i, 'err.notInArea'],
    [/not available/i, 'err.notAvailable'],
''',
'''    [/not in your area/i, 'err.notInArea'],
    [/delivery is not available/i, 'err.dlvUnavailable'],
    [/not available/i, 'err.notAvailable'],
''')

p.replace_once('packages/types/src/orderView.ts',
'''    [/invalid weekly hours/i, 'err.weeklyHours'],
    [/invalid price/i, 'err.price'],
    [/not linked to a franchise/i, 'err.noFranchise'],
''',
'''    [/invalid weekly hours/i, 'err.weeklyHours'],
    [/share your location for the delivery/i, 'err.dlvLocation'],
    [/outside the delivery distance/i, 'err.dlvTooFar'],
    [/minimum order for delivery/i, 'err.dlvMin'],
    [/the delivery fee changed/i, 'err.dlvChanged'],
    [/set the shop location first/i, 'err.shopLocationFirst'],
    [/pick one of each option|these options cannot be ordered/i, 'err.optionsChanged'],
    [/invalid delivery amount/i, 'field.err.money'],
    [/every option group needs|needs 1 to 30 choices|every choice needs|needs a choice that is available|at most 10 option/i, 'opt.err.choices'],
    [/invalid price/i, 'err.price'],
    [/price in the shop currency/i, 'err.priceCurrency'],
    [/this currency is not offered/i, 'err.currencyNotOffered'],
    [/your franchise sets this/i, 'err.setByFranchise'],
    [/price waiting on a request/i, 'err.answerWaiting'],
    [/coupon is in another currency/i, 'err.couponCurrency'],
    [/not linked to a franchise/i, 'err.noFranchise'],
''')

p.replace_once('packages/types/src/request.ts',
'''export const RequestRowSchema = z.object({
  id: z.string().uuid(), category_id: z.string().uuid(), note: z.string(), budget_minor: z.number().int().nullable(),
  payment_method: PaymentMethodSchema, status: z.enum(requestStatuses), order_id: z.string().uuid().nullable(),
''',
'''export const RequestRowSchema = z.object({
  id: z.string().uuid(), category_id: z.string().uuid(), note: z.string(), budget_minor: z.number().int().nullable(), currency: z.string().length(3).nullable().optional(),
  payment_method: PaymentMethodSchema, status: z.enum(requestStatuses), order_id: z.string().uuid().nullable(),
''')

p.replace_once('packages/types/src/request.ts',
'''export type RequestView = {
  id: string; categoryId: string; note: string; budgetMinor: number | null; paymentMethod: z.infer<typeof PaymentMethodSchema>;
  status: (typeof requestStatuses)[number]; orderId: string | null; createdAtMs: number; expiresAtMs: number;
''',
'''export type RequestView = {
  id: string; categoryId: string; note: string; budgetMinor: number | null; currency: string | null; paymentMethod: z.infer<typeof PaymentMethodSchema>;
  status: (typeof requestStatuses)[number]; orderId: string | null; createdAtMs: number; expiresAtMs: number;
''')

p.replace_once('packages/types/src/request.ts',
'''export const toRequestView = (r: z.infer<typeof RequestRowSchema>): RequestView => ({
  id: r.id, categoryId: r.category_id, note: r.note, budgetMinor: r.budget_minor, paymentMethod: r.payment_method, status: r.status,
  orderId: r.order_id, createdAtMs: Date.parse(r.created_at), expiresAtMs: Date.parse(r.expires_at),
''',
'''export const toRequestView = (r: z.infer<typeof RequestRowSchema>): RequestView => ({
  id: r.id, categoryId: r.category_id, note: r.note, budgetMinor: r.budget_minor, currency: r.currency ?? null, paymentMethod: r.payment_method, status: r.status,
  orderId: r.order_id, createdAtMs: Date.parse(r.created_at), expiresAtMs: Date.parse(r.expires_at),
''')

p.replace_once('packages/types/src/request.ts',
'''export const OfferRowSchema = z.object({
  id: z.string().uuid(), vendor_id: z.string().uuid(), shop_name: z.string(), price_minor: z.number().int(), eta_minutes: z.number().int(),
  distance_m: z.number().nullable(), created_at: z.string(),
});
export type RequestOfferView = { id: string; vendorId: string; shopName: string; priceMinor: number; etaMinutes: number; distanceM: number | null };
export const toOfferView = (r: z.infer<typeof OfferRowSchema>): RequestOfferView => ({
  id: r.id, vendorId: r.vendor_id, shopName: r.shop_name.trim() === '' ? 'Vendor' : r.shop_name, priceMinor: r.price_minor, etaMinutes: r.eta_minutes, distanceM: r.distance_m,
});
''',
'''export const OfferRowSchema = z.object({
  id: z.string().uuid(), vendor_id: z.string().uuid(), shop_name: z.string(), price_minor: z.number().int(), currency: z.string().length(3).nullable().optional(), eta_minutes: z.number().int(),
  distance_m: z.number().nullable(), created_at: z.string(),
});
export type RequestOfferView = { id: string; vendorId: string; shopName: string; priceMinor: number; currency: string | null; etaMinutes: number; distanceM: number | null };
export const toOfferView = (r: z.infer<typeof OfferRowSchema>): RequestOfferView => ({
  id: r.id, vendorId: r.vendor_id, shopName: r.shop_name.trim() === '' ? 'Vendor' : r.shop_name, priceMinor: r.price_minor, currency: r.currency ?? null, etaMinutes: r.eta_minutes, distanceM: r.distance_m,
});
''')

p.replace_once('packages/types/src/request.ts',
'''export const OpenRequestRowSchema = z.object({
  id: z.string().uuid(), category_id: z.string().uuid(), note: z.string(), budget_minor: z.number().int().nullable(),
  payment_method: PaymentMethodSchema, distance_m: z.number(), created_at: z.string(), expires_at: z.string(),
''',
'''export const OpenRequestRowSchema = z.object({
  id: z.string().uuid(), category_id: z.string().uuid(), note: z.string(), budget_minor: z.number().int().nullable(), currency: z.string().length(3).nullable().optional(),
  payment_method: PaymentMethodSchema, distance_m: z.number(), created_at: z.string(), expires_at: z.string(),
''')

p.replace_once('packages/types/src/request.ts',
'''export type OpenRequestView = {
  id: string; categoryId: string; note: string; budgetMinor: number | null; paymentMethod: z.infer<typeof PaymentMethodSchema>;
  distanceM: number; createdAtMs: number; expiresAtMs: number; myOfferStatus: 'offered' | 'chosen' | 'declined' | 'withdrawn' | null; myOfferId: string | null;
''',
'''export type OpenRequestView = {
  id: string; categoryId: string; note: string; budgetMinor: number | null; currency: string | null; paymentMethod: z.infer<typeof PaymentMethodSchema>;
  distanceM: number; createdAtMs: number; expiresAtMs: number; myOfferStatus: 'offered' | 'chosen' | 'declined' | 'withdrawn' | null; myOfferId: string | null;
''')

p.replace_once('packages/types/src/request.ts',
'''export const toOpenRequestView = (r: z.infer<typeof OpenRequestRowSchema>): OpenRequestView => ({
  id: r.id, categoryId: r.category_id, note: r.note, budgetMinor: r.budget_minor, paymentMethod: r.payment_method, distanceM: r.distance_m,
  createdAtMs: Date.parse(r.created_at), expiresAtMs: Date.parse(r.expires_at), myOfferStatus: r.my_offer_status, myOfferId: r.my_offer_id,
''',
'''export const toOpenRequestView = (r: z.infer<typeof OpenRequestRowSchema>): OpenRequestView => ({
  id: r.id, categoryId: r.category_id, note: r.note, budgetMinor: r.budget_minor, currency: r.currency ?? null, paymentMethod: r.payment_method, distanceM: r.distance_m,
  createdAtMs: Date.parse(r.created_at), expiresAtMs: Date.parse(r.expires_at), myOfferStatus: r.my_offer_status, myOfferId: r.my_offer_id,
''')

p.replace_once('packages/types/src/shopfront.test.ts',
'''  it('reads an Offer card row from the database', () => {
    const row = { offer_id: ID, vendor_id: ID2, shop_name: 'Shop', title: 'Fix tap', price_minor: 30000, discount_price_minor: 20000, discount_ends_on: null, photo_path: null, discount_percent: 33, distance_m: 455 };
    expect(toOfferCard(OfferCardRowSchema.parse(row))).toEqual({ offerId: ID, vendorId: ID2, shopName: 'Shop', title: 'Fix tap', priceMinor: 30000, payMinor: 20000, discountPercent: 33, photoPath: null, distanceM: 455 });
    expect(toOfferCard(OfferCardRowSchema.parse({ ...row, distance_m: null, discount_percent: undefined })).distanceM).toBeNull();
''',
'''  it('reads an Offer card row from the database', () => {
    const row = { offer_id: ID, vendor_id: ID2, shop_name: 'Shop', title: 'Fix tap', price_minor: 30000, currency: 'USD', discount_price_minor: 20000, discount_ends_on: null, photo_path: null, discount_percent: 33, distance_m: 455 };
    expect(toOfferCard(OfferCardRowSchema.parse(row))).toEqual({ offerId: ID, vendorId: ID2, shopName: 'Shop', title: 'Fix tap', priceMinor: 30000, payMinor: 20000, currency: 'USD', discountPercent: 33, photoPath: null, distanceM: 455 });
    expect(toOfferCard(OfferCardRowSchema.parse({ ...row, distance_m: null, discount_percent: undefined })).distanceM).toBeNull();
''')

p.replace_once('packages/types/src/shopfront.ts',
'''import { offerPrice } from './offerPrice';
import { toItemType, type ItemType } from './domain';

''',
'''import { offerPrice } from './offerPrice';
import { DeliveryRowSchema } from './delivery';
import { toItemType, type ItemType } from './domain';
import { OptionRowsSchema, toOptionGroups, type OptionGroup } from './options';

''')

p.replace_once('packages/types/src/shopfront.ts',
'''  offer_id: z.string().uuid(), vendor_id: z.string().uuid(), shop_name: z.string().nullable().optional(), title: z.string(),
  price_minor: z.number().int(), discount_price_minor: z.number().int(), discount_ends_on: z.string().nullable().optional(),
  photo_path: z.string().nullable().optional(), discount_percent: z.number().int().nullable().optional(), distance_m: z.number().nullable().optional(),
''',
'''  offer_id: z.string().uuid(), vendor_id: z.string().uuid(), shop_name: z.string().nullable().optional(), title: z.string(),
  price_minor: z.number().int(), currency: z.string().length(3).nullable().optional(), discount_price_minor: z.number().int(), discount_ends_on: z.string().nullable().optional(),
  photo_path: z.string().nullable().optional(), discount_percent: z.number().int().nullable().optional(), distance_m: z.number().nullable().optional(),
''')

p.replace_once('packages/types/src/shopfront.ts',
'''/** priceMinor is the Normal price, payMinor the live Discount price. */
export type OfferCard = { offerId: string; vendorId: string; shopName: string; title: string; priceMinor: number; payMinor: number; discountPercent: number | null; photoPath: string | null; distanceM: number | null };
export const toOfferCard = (r: z.infer<typeof OfferCardRowSchema>): OfferCard => ({
  offerId: r.offer_id, vendorId: r.vendor_id, shopName: r.shop_name ?? '', title: r.title, priceMinor: r.price_minor, payMinor: r.discount_price_minor,
  discountPercent: r.discount_percent ?? null, photoPath: r.photo_path ?? null, distanceM: r.distance_m ?? null,
''',
'''/** priceMinor is the Normal price, payMinor the live Discount price. */
export type OfferCard = { offerId: string; vendorId: string; shopName: string; title: string; priceMinor: number; payMinor: number; currency: string | null; discountPercent: number | null; photoPath: string | null; distanceM: number | null };
export const toOfferCard = (r: z.infer<typeof OfferCardRowSchema>): OfferCard => ({
  offerId: r.offer_id, vendorId: r.vendor_id, shopName: r.shop_name ?? '', title: r.title, priceMinor: r.price_minor, payMinor: r.discount_price_minor, currency: r.currency ?? null,
  discountPercent: r.discount_percent ?? null, photoPath: r.photo_path ?? null, distanceM: r.distance_m ?? null,
''')

p.replace_once('packages/types/src/shopfront.ts',
'''export const OfferFrontRowSchema = z.object({
  id: z.string().uuid(), type: z.string().optional(), title: z.string(), price_minor: z.number().int(), duration_minutes: z.number().int().nullable().optional(),
  discount_price_minor: z.number().int().nullable().optional(), discount_ends_on: z.string().nullable().optional(),
  section_id: z.string().uuid().nullable().optional(), stock: z.number().int().nullable().optional(), available: z.boolean().optional(),
  photo_path: z.string().nullable().optional(),
});
/** priceMinor is the Normal price; payMinor is what is charged today (the Discount price while it is live). */
export type OfferFront = { id: string; type: ItemType; title: string; priceMinor: number; payMinor: number; discountPercent: number | null; durationMinutes: number | undefined; sectionId: string | null; stock: number | null; available: boolean; soldOut: boolean; photoPath: string | null };
/** Sold out when the shop switched it off for today, or a counted item has none left. */
''',
'''export const OfferFrontRowSchema = z.object({
  id: z.string().uuid(), type: z.string().optional(), title: z.string(), price_minor: z.number().int(), currency: z.string().length(3).nullable().optional(), duration_minutes: z.number().int().nullable().optional(),
  discount_price_minor: z.number().int().nullable().optional(), discount_ends_on: z.string().nullable().optional(),
  section_id: z.string().uuid().nullable().optional(), stock: z.number().int().nullable().optional(), available: z.boolean().optional(),
  photo_path: z.string().nullable().optional(), offer_option_groups: OptionRowsSchema.optional(),
});
/** priceMinor is the Normal price; payMinor is what is charged today (the Discount price while it is live). */
export type OfferFront = { id: string; type: ItemType; title: string; priceMinor: number; payMinor: number; currency: string | null; discountPercent: number | null; durationMinutes: number | undefined; sectionId: string | null; stock: number | null; available: boolean; soldOut: boolean; photoPath: string | null; options: OptionGroup[] };
/** Sold out when the shop switched it off for today, or a counted item has none left. */
''')

p.replace_once('packages/types/src/shopfront.ts',
'''  const price = offerPrice(r.price_minor, r.discount_price_minor, r.discount_ends_on);
  return { id: r.id, type: toItemType(r.type), title: r.title, priceMinor: r.price_minor, payMinor: price.payMinor, discountPercent: price.percent, durationMinutes: r.duration_minutes ?? undefined, sectionId: r.section_id ?? null, stock, available, soldOut: isSoldOut(available, stock), photoPath: r.photo_path ?? null };
};
''',
'''  const price = offerPrice(r.price_minor, r.discount_price_minor, r.discount_ends_on);
  return { id: r.id, type: toItemType(r.type), title: r.title, priceMinor: r.price_minor, payMinor: price.payMinor, currency: r.currency ?? null, discountPercent: price.percent, durationMinutes: r.duration_minutes ?? undefined, sectionId: r.section_id ?? null, stock, available, soldOut: isSoldOut(available, stock), photoPath: r.photo_path ?? null, options: toOptionGroups(r.offer_option_groups) };
};
''')

p.replace_once('packages/types/src/shopfront.ts',
'''export const CouponRowSchema = z.object({
  id: z.string().uuid(), code: z.string(), percent_off: z.number().int().nullable(), amount_off_minor: z.number().int().nullable(),
  min_total_minor: z.number().int(), max_uses: z.number().int().nullable(), used_count: z.number().int(), expires_at: z.string().nullable(), active: z.boolean(),
});
export type CouponView = { id: string; code: string; percentOff: number | null; amountOffMinor: number | null; minTotalMinor: number; maxUses: number | null; usedCount: number; expiresAtMs: number | null; active: boolean };
export const toCouponView = (r: z.infer<typeof CouponRowSchema>): CouponView => ({
  id: r.id, code: r.code, percentOff: r.percent_off, amountOffMinor: r.amount_off_minor, minTotalMinor: r.min_total_minor,
  maxUses: r.max_uses, usedCount: r.used_count, expiresAtMs: r.expires_at === null ? null : Date.parse(r.expires_at), active: r.active,
''',
'''export const CouponRowSchema = z.object({
  id: z.string().uuid(), code: z.string(), percent_off: z.number().int().nullable(), amount_off_minor: z.number().int().nullable(), currency: z.string().length(3).nullable().optional(),
  min_total_minor: z.number().int(), max_uses: z.number().int().nullable(), used_count: z.number().int(), expires_at: z.string().nullable(), active: z.boolean(),
});
export type CouponView = { id: string; code: string; percentOff: number | null; amountOffMinor: number | null; currency: string | null; minTotalMinor: number; maxUses: number | null; usedCount: number; expiresAtMs: number | null; active: boolean };
export const toCouponView = (r: z.infer<typeof CouponRowSchema>): CouponView => ({
  id: r.id, code: r.code, percentOff: r.percent_off, amountOffMinor: r.amount_off_minor, currency: r.currency ?? null, minTotalMinor: r.min_total_minor,
  maxUses: r.max_uses, usedCount: r.used_count, expiresAtMs: r.expires_at === null ? null : Date.parse(r.expires_at), active: r.active,
''')

p.replace_once('packages/types/src/shopfront.ts',
'''  profile_photo_path: z.string().nullable(),
  logo_path: z.string().nullable().optional(), banner_path: z.string().nullable().optional(), verified: z.boolean().optional(), founding: z.boolean().optional(), theme_color: z.string().nullable().optional(),
  rating: z.object({ average: z.number().nullable(), count: z.number().int() }).nullable(),
  sections: z.array(z.object({ id: z.string().uuid(), title: z.string() })),
  offers: z.array(z.object({ id: z.string().uuid(), type: z.string().optional(), title: z.string(), price_minor: z.number().int(), discount_price_minor: z.number().int().nullable().optional(), discount_percent: z.number().int().nullable().optional(), section_id: z.string().uuid().nullable(), sold_out: z.boolean() })),
});
''',
'''  profile_photo_path: z.string().nullable(),
  logo_path: z.string().nullable().optional(), banner_path: z.string().nullable().optional(), verified: z.boolean().optional(), founding: z.boolean().optional(), theme_color: z.string().nullable().optional(), currency: z.string().length(3).nullable().optional(),
  delivery: DeliveryRowSchema.omit({ currency: true }).nullable().optional(),
  rating: z.object({ average: z.number().nullable(), count: z.number().int() }).nullable(),
  sections: z.array(z.object({ id: z.string().uuid(), title: z.string() })),
  offers: z.array(z.object({ id: z.string().uuid(), type: z.string().optional(), title: z.string(), price_minor: z.number().int(), discount_price_minor: z.number().int().nullable().optional(), discount_percent: z.number().int().nullable().optional(), section_id: z.string().uuid().nullable(), sold_out: z.boolean(), options: z.array(z.object({ title: z.string(), pick: z.string(), choices: z.array(z.object({ title: z.string(), extra_minor: z.number().int() })) })).optional() })),
});
''')

p.replace_once('packages/ui/src/OrderViews.tsx',
'''      <H2>{title}</H2>
      <Text style={{ ...nativeText.body }}>{statusLabel[order.status]} · {formatMoney(order.totalMinor)}</Text>
      <Muted>{formatOrderTime(order) ?? translate('order.noTimeBooked')} · {paymentLabel[order.paymentMethod]}</Muted>
''',
'''      <H2>{title}</H2>
      <Text style={{ ...nativeText.body }}>{statusLabel[order.status]} · {formatMoney(order.totalMinor, order.currency)}</Text>
      <Muted>{formatOrderTime(order) ?? translate('order.noTimeBooked')} · {paymentLabel[order.paymentMethod]}</Muted>
''')

p.replace_once('packages/ui/src/OrderViews.tsx',
'''      <H2>{title}</H2>
      <Text style={{ ...nativeText.body }}>{statusText}{request.budgetMinor !== null ? ` · ${translate('request.budget', { amount: formatMoney(request.budgetMinor) })}` : ''}</Text>
      <Muted>{request.note.trim() === '' ? translate('request.noDetails') : request.note} · {paymentLabel[request.paymentMethod]}</Muted>
''',
'''      <H2>{title}</H2>
      <Text style={{ ...nativeText.body }}>{statusText}{request.budgetMinor !== null ? ` · ${translate('request.budget', { amount: formatMoney(request.budgetMinor, request.currency) })}` : ''}</Text>
      <Muted>{request.note.trim() === '' ? translate('request.noDetails') : request.note} · {paymentLabel[request.paymentMethod]}</Muted>
''')

p.replace_once('packages/ui/src/OrderViews.tsx',
'''      {items.map((i) => (
        <Text key={i.id} style={{ ...nativeText.body }}>{i.quantity} × {i.title} · {formatMoney(i.priceMinor * i.quantity)}</Text>
      ))}
    </Card>
''',
'''      {items.map((i) => (
        <View key={i.id}>
          <Text style={{ ...nativeText.body }}>{i.quantity} × {i.title} · {formatMoney(i.priceMinor * i.quantity, order.currency)}</Text>
          {i.choices ? <Muted>{i.choices}</Muted> : null}
        </View>
      ))}
      {order.deliveryFeeMinor > 0 ? <Text style={{ ...nativeText.body }}>{translate('order.deliveryFee')} · {formatMoney(order.deliveryFeeMinor, order.currency)}</Text> : null}
    </Card>
''')

p.replace_once('packages/ui/src/OrderViews.tsx',
'''          <View key={x.id} style={{ gap: spacing.sm }}>
            <Text style={{ ...nativeText.body }}>{x.description} · {formatMoney(x.amountMinor)}</Text>
            <Muted>{extraStatusLabel[x.status]}</Muted>
''',
'''          <View key={x.id} style={{ gap: spacing.sm }}>
            <Text style={{ ...nativeText.body }}>{x.description} · {formatMoney(x.amountMinor, order.currency)}</Text>
            <Muted>{extraStatusLabel[x.status]}</Muted>
''')

p.replace_once('packages/ui/src/OrderViews.tsx',
'''    <Card>
      <Text style={{ ...nativeText.h1 }}>{translate('order.total', { amount: formatMoney(order.totalMinor) })}</Text>
      <Muted>{translate('order.priceLocked')}</Muted>
''',
'''    <Card>
      <Text style={{ ...nativeText.h1 }}>{translate('order.total', { amount: formatMoney(order.totalMinor, order.currency) })}</Text>
      <Muted>{translate('order.priceLocked')}</Muted>
''')

p.replace_once('packages/vendor-core/src/shop.ts',
'''import { labelMap, translate } from '@lelelolo/i18n';
import { ItemTypeSchema, PaymentMethodSchema, ServiceLocationSchema, type ItemType, type ScheduleSlot, type ServiceLocationValue } from '@lelelolo/types';

''',
'''import { labelMap, translate } from '@lelelolo/i18n';
import { ItemTypeSchema, OptionGroupSchema, PaymentMethodSchema, ServiceLocationSchema, type ItemType, type ScheduleSlot, type ServiceLocationValue } from '@lelelolo/types';

''')

p.replace_once('packages/vendor-core/src/shop.ts',
'''  priceMinor: z.number().int().nonnegative(),
  /** Discount price (below the Normal price) and the last day it applies (yyyy-mm-dd); both optional. */
''',
'''  priceMinor: z.number().int().nonnegative(),
  /** The currency the prices were typed in. Another one than the shop's means: hidden until the price is typed again. */
  currency: z.string().length(3).nullable().optional(),
  /** Discount price (below the Normal price) and the last day it applies (yyyy-mm-dd); both optional. */
''')

p.replace_once('packages/vendor-core/src/shop.ts',
'''  stock: z.number().int().nonnegative().nullable().optional(),
  /** Picture of the item (set with set_offer_photo, never sent with the item). */
''',
'''  stock: z.number().int().nonnegative().nullable().optional(),
  /** Options: groups of choices with their own extra price. Not loaded = undefined, and then a save leaves them alone. */
  options: z.array(OptionGroupSchema).optional(),
  /** Picture of the item (set with set_offer_photo, never sent with the item). */
''')

p.replace_once('packages/vendor-core/src/shop.ts',
'''  serviceLocation: locationsFor.product.includes(o.serviceLocation) ? o.serviceLocation : 'vendor_delivers',
});

/** The same item: by server id, or the very same draft while it has none. */
''',
'''  serviceLocation: locationsFor.product.includes(o.serviceLocation) ? o.serviceLocation : 'vendor_delivers',
});

/** The shop changed its currency after this price was typed, so the item stays hidden until the vendor types the new price. */
export const needsNewPrice = (o: OfferDraft, shopCurrency: string | null): boolean => shopCurrency !== null && o.currency != null && o.currency !== shopCurrency;

/** The same item: by server id, or the very same draft while it has none. */
''')

p.replace_once('readme.txt',
'''  == Unreleased (goes into the next major push) ==
  2026-12-30  Services and Products are separate (migration 0110, applied to TEST; patch 299): two screens in the vendor app with Edit service, Edit product and Move to Products, two parts on the customer order screen and the website shop page. Products have Stock, no duration and need no time slot. Each item is saved on its own, so an old phone copy no longer undoes other changes.
''',
'''  == Unreleased (goes into the next major push) ==
  2026-12-30  Shop currency (migration 0111, patch 303, not yet applied to TEST): each shop has its own currency. Master: Currencies offered per country and Exchange rate (Country settings). Franchise: default and Vendor may change currency (new page Vendor rules). Vendor: Account, Shop currency. Prices are never converted: items are hidden until the new price is typed. Orders keep their currency; earnings, customers and franchise numbers show one total per currency.
  2026-12-30  Delivery fee and Minimum order (migration 0112, patch 303, not yet applied to TEST): Fixed fee or By distance, Free delivery over, Delivery distance limit, set by the vendor (Account, Delivery fee) or the franchise (Vendor rules, for one vendor or all). Shown on its own line before ordering and locked with the order.
  2026-12-30  Options (migration 0112, patch 303): groups of choices on a service or product (Pick one or Pick several), each with its own extra price, in the vendor app, the customer app, the order page and the website shop page.
  2026-12-30  Services and Products are separate (migration 0110, applied to TEST; patch 299): two screens in the vendor app with Edit service, Edit product and Move to Products, two parts on the customer order screen and the website shop page. Products have Stock, no duration and need no time slot. Each item is saved on its own, so an old phone copy no longer undoes other changes.
''')

p.apply()
