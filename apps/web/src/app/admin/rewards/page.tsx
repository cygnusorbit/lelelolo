'use client';
import { useMemo, useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, H2, Muted, Notice, Row, Select, Switch, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type TokenType = { id: string; code: string; name: string; earnable: boolean; spendable: boolean };
type Rule = {
  id: string; action: string; audience: 'customer' | 'vendor' | 'driver' | 'franchise'; coins: number; xp: number; hold_days: number; once_per_user: boolean; daily_cap: number | null; active: boolean;
  franchise_id: string | null; starts_at: string | null; ends_at: string | null; min_order_minor: number | null; min_rating: number | null; weekly_cap: number | null; budget_coins: number | null; badge_code: string | null;
};
type Cost = { action: string; grants: number; coins: number; pending: number; reversed: number };
type Rate = { id: string; tokens: number; fiat_minor: number; starts_at: string };
type Badge = { code: string; name_en: string; name_th: string; icon: string; active: boolean };
type Franchise = { id: string; name: string };

const ACTIONS = [
  { value: 'order_done', label: 'An order is done' }, { value: 'review_written', label: 'A review is written' }, { value: 'review_with_photo', label: 'A review has a photo' },
  { value: 'review_5_star', label: 'A provider gets a 5-star review' }, { value: 'vendor_no_show', label: 'A provider did not show up (customer)' }, { value: 'vendor_late_cancel', label: 'A provider cancelled late (customer)' },
  { value: 'vendor_invited_first_job', label: 'An invited provider finished a first job (inviter)' }, { value: 'invited_vendor_first_job', label: 'An invited provider finished a first job (new provider)' }, { value: 'handyman_joined', label: 'A handyman a customer invited joined' },
];
const AUDIENCES = [{ value: 'customer', label: 'Customer' }, { value: 'vendor', label: 'Provider' }];
const RATINGS = [{ value: '', label: 'Any' }, ...[2, 3, 4, 5].map((n) => ({ value: String(n), label: `${n} stars or more` }))];
const actionLabel = (a: string) => ACTIONS.find((x) => x.value === a)?.label ?? a;
const baht = (minor: number) => `฿${(minor / 100).toLocaleString('en-US', { minimumFractionDigits: minor % 100 === 0 ? 0 : 2, maximumFractionDigits: 2 })}`;
const whole = (s: string, min: number, max: number) => s.trim() === '' || (Number.isInteger(Number(s)) && Number(s) >= min && Number(s) <= max);
const optInt = (s: string): number | null => (s.trim() === '' ? null : Number(s));
/** Baht typed as "12" or "12.50" to satang; null when it is not a valid amount. */
const toSatang = (s: string): number | null => (/^\d{1,9}(\.\d{1,2})?$/.test(s.trim()) ? Math.round(Number(s.trim()) * 100) : null);
const day = (iso: string | null) => (iso ? new Date(iso).toLocaleDateString() : '');

export default function Rewards() {
  const client = getClient();
  const none = { data: null, error: { message: 'not connected' } };
  const types = useLoad<TokenType[]>(async () => (client ? client.from('token_types').select('id, code, name, earnable, spendable').order('code') : none));
  const rules = useLoad<Rule[]>(async () => (client ? client.from('reward_rules').select('id, action, audience, coins, xp, hold_days, once_per_user, daily_cap, active, franchise_id, starts_at, ends_at, min_order_minor, min_rating, weekly_cap, budget_coins, badge_code').order('action') : none));
  const cost = useLoad<Cost[]>(async () => (client ? client.rpc('reward_cost_report', { p_days: 30 }) : none));
  const rates = useLoad<Rate[]>(async () => (client ? client.from('token_rates').select('id, tokens, fiat_minor, starts_at').order('starts_at', { ascending: false }) : none));
  const badges = useLoad<Badge[]>(async () => (client ? client.from('badges').select('code, name_en, name_th, icon, active').order('code') : none));
  const franchises = useLoad<Franchise[]>(async () => (client ? client.from('franchises').select('id, name').eq('is_master', false).order('name') : none));
  const coin = types.data?.find((t) => t.code === 'COIN') ?? null;
  const { busy, message, run } = useAction();
  const now = Date.now();
  const current = useMemo(() => (rates.data ?? []).find((r) => Date.parse(r.starts_at) <= now) ?? null, [rates.data, now]);
  const areaName = (id: string | null) => (id === null ? 'Every area' : franchises.data?.find((f) => f.id === id)?.name ?? id.slice(0, 8));

  // ----- Coins and their value -----
  const createCoin = () => run(async () => (client ? client.from('token_types').insert({ code: 'COIN', name: 'Coins' }) : none), 'Coins are set up', types.reload);
  const patchCoin = (v: boolean) => run(async () => (client && coin ? client.from('token_types').update({ earnable: v }).eq('id', coin.id) : none), 'Saved', types.reload);
  const [rateCoins, setRateCoins] = useState('100');
  const [rateBaht, setRateBaht] = useState('1');
  const [rateFrom, setRateFrom] = useState('');
  const rateSatang = toSatang(rateBaht);
  const rateValid = whole(rateCoins, 1, 1000000) && rateCoins.trim() !== '' && rateSatang !== null;
  const saveRate = () => run(async () => (client && rateSatang !== null ? client.rpc('set_coin_rate', { p_tokens: Number(rateCoins), p_fiat_minor: rateSatang, p_starts_at: rateFrom ? new Date(rateFrom).toISOString() : null }) : none), 'Coin value saved', rates.reload);
  const cancelRate = (id: string) => run(async () => (client ? client.rpc('cancel_coin_rate', { p_rate: id }) : none), 'Planned value removed', rates.reload);

  // ----- Badges -----
  const [bCode, setBCode] = useState('');
  const [bEn, setBEn] = useState('');
  const [bTh, setBTh] = useState('');
  const [bIcon, setBIcon] = useState('ribbon');
  const badgeValid = /^[a-z0-9_]{2,40}$/.test(bCode) && bEn.trim().length > 0 && bTh.trim().length > 0 && /^[a-z0-9-]{2,40}$/.test(bIcon);
  const addBadge = async () => {
    if (!client) return;
    const ok = await run(async () => client.from('badges').insert({ code: bCode, name_en: bEn.trim(), name_th: bTh.trim(), icon: bIcon }), 'Badge added', badges.reload);
    if (ok) { setBCode(''); setBEn(''); setBTh(''); setBIcon('ribbon'); }
  };
  const patchBadge = (code: string, active: boolean) => run(async () => (client ? client.from('badges').update({ active }).eq('code', code) : none), 'Saved', badges.reload);

  // ----- Rules -----
  const [action, setAction] = useState('order_done');
  const [audience, setAudience] = useState('customer');
  const [coins, setCoins] = useState('');
  const [cap, setCap] = useState('');
  const [weekCap, setWeekCap] = useState('');
  const [xp, setXp] = useState('');
  const [hold, setHold] = useState('');
  const [once, setOnce] = useState(false);
  const [area, setArea] = useState('');
  const [from, setFrom] = useState('');
  const [until, setUntil] = useState('');
  const [minOrder, setMinOrder] = useState('');
  const [minRating, setMinRating] = useState('');
  const [budget, setBudget] = useState('');
  const [badge, setBadge] = useState('');
  const minOrderSatang = minOrder.trim() === '' ? null : toSatang(minOrder);
  const datesValid = !from || !until || new Date(until) > new Date(from);
  const ruleValid = whole(coins, 0, 100000) && whole(cap, 1, 1000) && whole(weekCap, 1, 1000) && whole(xp, 0, 100000) && whole(hold, 0, 60) && whole(budget, 1, 100000000)
    && (minOrder.trim() === '' || minOrderSatang !== null) && datesValid && ((optInt(coins) ?? 0) > 0 || (optInt(xp) ?? 0) > 0 || badge !== '');
  const addRule = async () => {
    if (!client || !ruleValid) return;
    const ok = await run(async () => client.from('reward_rules').insert({
      action, audience, coins: optInt(coins) ?? 0, xp: optInt(xp) ?? 0, hold_days: optInt(hold) ?? 0, once_per_user: once, daily_cap: optInt(cap), weekly_cap: optInt(weekCap),
      franchise_id: area || null, starts_at: from ? new Date(from).toISOString() : null, ends_at: until ? new Date(until).toISOString() : null,
      min_order_minor: minOrderSatang, min_rating: minRating ? Number(minRating) : null, budget_coins: optInt(budget), badge_code: badge || null,
    }), 'Rule added', async () => { await rules.reload(); await cost.reload(); });
    if (ok) { setCoins(''); setCap(''); setWeekCap(''); setXp(''); setHold(''); setOnce(false); setArea(''); setFrom(''); setUntil(''); setMinOrder(''); setMinRating(''); setBudget(''); setBadge(''); }
  };
  const patchRule = (id: string, change: Partial<Pick<Rule, 'active' | 'once_per_user'>>) => run(async () => (client ? client.from('reward_rules').update(change).eq('id', id) : none), 'Saved', rules.reload);
  const removeRule = (id: string) => { if (window.confirm('Remove this rule? Rewards already given stay.')) void run(async () => (client ? client.from('reward_rules').delete().eq('id', id) : none), 'Rule removed', rules.reload); };
  const conditions = (r: Rule) => [
    r.min_order_minor !== null ? `order ≥ ${baht(r.min_order_minor)}` : '', r.min_rating !== null ? `${r.min_rating}★ or more` : '',
    r.starts_at ? `from ${day(r.starts_at)}` : '', r.ends_at ? `until ${day(r.ends_at)}` : '', r.daily_cap !== null ? `${r.daily_cap}/day` : '', r.weekly_cap !== null ? `${r.weekly_cap}/week` : '',
    r.budget_coins !== null ? `budget ${r.budget_coins} coins` : '', r.hold_days > 0 ? `held ${r.hold_days} days` : '',
  ].filter(Boolean).join(' · ') || 'None';

  return (
    <Shell area="master" title="Rewards">
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <Card>
        <H2>Coins and their value</H2>
        <Muted>Coins are earned only: people cannot buy them, cash them out or send them to others. The value shows in the apps next to the balance and is recorded on every reward when it is earned; rewards earned before a value was set keep ฿0.</Muted>
        {types.error ? <Notice kind="error">{types.error}</Notice> : null}
        {coin ? <Switch label={coin.earnable ? 'People can earn coins' : 'Earning is paused'} value={coin.earnable} disabled={busy} onChange={(v) => { void patchCoin(v); }} /> : <Row><Button label="Set up coins" onClick={() => { void createCoin(); }} disabled={busy || types.loading} /></Row>}
        <Muted>{current ? `Now: ${current.tokens} coins = ${baht(current.fiat_minor)} (since ${new Date(current.starts_at).toLocaleString()}).` : 'No value set yet: the apps show coins without a baht amount.'}</Muted>
        <Row>
          <Field label="Coins" value={rateCoins} onChange={setRateCoins} inputMode="numeric" maxLength={7} />
          <Field label="are worth (baht)" value={rateBaht} onChange={setRateBaht} inputMode="decimal" maxLength={12} />
          <Field label="Starting (optional, empty = now)" value={rateFrom} onChange={setRateFrom} type="datetime-local" />
        </Row>
        <Row><Button label="Save coin value" disabled={busy || !coin || !rateValid} onClick={() => { void saveRate(); }} /></Row>
        {rates.error ? <Notice kind="error">{rates.error}</Notice> : null}
        <Table head={['From', 'Value', 'Status', '']} empty="No values yet." loading={rates.loading}
          rows={(rates.data ?? []).map((r) => {
            const future = Date.parse(r.starts_at) > now;
            return [new Date(r.starts_at).toLocaleString(), `${r.tokens} coins = ${baht(r.fiat_minor)}`, future ? 'Planned' : r.id === current?.id ? 'In use' : 'Past',
              future ? <Button key={r.id} label="Remove" variant="secondary" disabled={busy} onClick={() => { void cancelRate(r.id); }} /> : ''];
          })} />
      </Card>
      <Card>
        <H2>Badges</H2>
        <Muted>A badge is given once per person by a rule and shows on the Rewards screen. The icon is an Ionicons name (for example ribbon, star, trophy, medal, flame).</Muted>
        {badges.error ? <Notice kind="error">{badges.error}</Notice> : null}
        <Table head={['Code', 'English', 'Thai', 'Icon', 'Active']} empty="No badges yet." loading={badges.loading}
          rows={(badges.data ?? []).map((b) => [b.code, b.name_en, b.name_th, b.icon, <Switch key={b.code} label={b.active ? `Shown: ${b.name_en}` : `Hidden: ${b.name_en}`} value={b.active} disabled={busy} onChange={(v) => { void patchBadge(b.code, v); }} />])} />
        <Row>
          <Field label="Code (a-z, 0-9, _)" value={bCode} onChange={(v) => setBCode(v.toLowerCase())} maxLength={40} />
          <Field label="Name in English" value={bEn} onChange={setBEn} maxLength={40} />
          <Field label="Name in Thai" value={bTh} onChange={setBTh} maxLength={40} />
          <Field label="Icon" value={bIcon} onChange={(v) => setBIcon(v.toLowerCase())} maxLength={40} />
        </Row>
        <Row><Button label="Add badge" disabled={busy || !badgeValid} onClick={() => { void addBadge(); }} /></Row>
      </Card>
      <Card>
        <H2>Reward rules</H2>
        <Muted>One active rule per action, audience and area. A rule for one area wins over the rule for every area. Conditions are optional; minimum order value applies to order rewards, minimum rating to review rewards. A rule must give coins, XP or a badge.</Muted>
        {rules.error ? <Notice kind="error">{rules.error}</Notice> : null}
        <Table
          head={['When', 'Who', 'Area', 'Coins', 'XP', 'Badge', 'Conditions', 'Once only', 'Active', '']}
          empty="No rules yet."
          loading={rules.loading}
          rows={(rules.data ?? []).map((r) => [
            actionLabel(r.action), r.audience === 'vendor' ? 'Provider' : r.audience === 'customer' ? 'Customer' : r.audience, areaName(r.franchise_id), String(r.coins), String(r.xp), r.badge_code ?? '', conditions(r),
            <Switch key={`o${r.id}`} label={r.once_per_user ? 'Yes' : 'No'} value={r.once_per_user} disabled={busy} onChange={(v) => { void patchRule(r.id, { once_per_user: v }); }} />,
            <Switch key={`a${r.id}`} label={r.active ? 'On' : 'Off'} value={r.active} disabled={busy} onChange={(v) => { void patchRule(r.id, { active: v }); }} />,
            <Button key={`d${r.id}`} label="Remove" variant="secondary" disabled={busy} onClick={() => removeRule(r.id)} />,
          ])}
        />
        <Row>
          <Select label="When" value={action} onChange={setAction} options={ACTIONS} />
          <Select label="Who gets it" value={audience} onChange={setAudience} options={AUDIENCES} />
          <Select label="Area" value={area} onChange={setArea} options={[{ value: '', label: 'Every area' }, ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />
        </Row>
        <Row>
          <Field label="Coins" value={coins} onChange={setCoins} inputMode="numeric" maxLength={6} />
          <Field label="XP (optional)" value={xp} onChange={setXp} inputMode="numeric" maxLength={6} />
          <Select label="Badge (optional)" value={badge} onChange={setBadge} options={[{ value: '', label: 'No badge' }, ...(badges.data ?? []).filter((b) => b.active).map((b) => ({ value: b.code, label: b.name_en }))]} />
        </Row>
        <Row>
          <Field label="From (optional)" value={from} onChange={setFrom} type="date" />
          <Field label="Until (optional)" value={until} onChange={setUntil} type="date" />
          <Field label="Minimum order (baht, optional)" value={minOrder} onChange={setMinOrder} inputMode="decimal" maxLength={12} />
          <Select label="Minimum rating" value={minRating} onChange={setMinRating} options={RATINGS} />
        </Row>
        <Row>
          <Field label="Hold for days (optional)" value={hold} onChange={setHold} inputMode="numeric" maxLength={2} />
          <Field label="Max per day (optional)" value={cap} onChange={setCap} inputMode="numeric" maxLength={4} />
          <Field label="Max per week (optional)" value={weekCap} onChange={setWeekCap} inputMode="numeric" maxLength={4} />
          <Field label="Total coin budget (optional)" value={budget} onChange={setBudget} inputMode="numeric" maxLength={9} />
        </Row>
        <Switch label={once ? 'Only the first time per person' : 'Every time'} value={once} onChange={setOnce} />
        {!datesValid ? <Notice kind="error">"Until" must be after "From".</Notice> : null}
        <Row><Button label="Add rule" onClick={() => { void addRule(); }} disabled={busy || !coin || !ruleValid} /></Row>
      </Card>
      <Card>
        <H2>What rewards cost (last 30 days)</H2>
        <Muted>Coins paid out by action, rewards still on hold, and rewards taken back. One person can earn at most 20 rewards a day whatever the rules say.</Muted>
        {cost.error ? <Notice kind="error">{cost.error}</Notice> : null}
        <Table head={['Action', 'Times given', 'Coins paid', 'On hold', 'Taken back']} empty="Nothing paid yet." loading={cost.loading}
          rows={(cost.data ?? []).map((c) => [actionLabel(c.action), String(c.grants), String(c.coins), String(c.pending), String(c.reversed)])} />
      </Card>
    </Shell>
  );
}
