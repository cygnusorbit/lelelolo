'use client';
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
