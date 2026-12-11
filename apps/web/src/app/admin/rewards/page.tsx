'use client';
import { useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, H2, Muted, Notice, Row, Select, Switch, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type TokenType = { id: string; code: string; name: string; earnable: boolean; spendable: boolean };
type Rule = { id: string; action: string; audience: 'customer' | 'vendor' | 'driver' | 'franchise'; coins: number; once_per_user: boolean; daily_cap: number | null; active: boolean };
const ACTIONS = [{ value: 'order_done', label: 'An order is done' }];
const AUDIENCES = [{ value: 'customer', label: 'Customer' }, { value: 'vendor', label: 'Provider' }];
const actionLabel = (a: string) => ACTIONS.find((x) => x.value === a)?.label ?? a;

export default function Rewards() {
  const client = getClient();
  const types = useLoad<TokenType[]>(async () => (client ? client.from('token_types').select('id, code, name, earnable, spendable').order('code') : { data: null, error: { message: 'not connected' } }));
  const rules = useLoad<Rule[]>(async () => (client ? client.from('reward_rules').select('id, action, audience, coins, once_per_user, daily_cap, active').order('action') : { data: null, error: { message: 'not connected' } }));
  const coin = types.data?.find((t) => t.code === 'COIN') ?? null;
  const [action, setAction] = useState('order_done');
  const [audience, setAudience] = useState('customer');
  const [coins, setCoins] = useState('');
  const [cap, setCap] = useState('');
  const [once, setOnce] = useState(false);
  const { busy, message, run } = useAction();

  const createCoin = () => run(async () => (client ? client.from('token_types').insert({ code: 'COIN', name: 'Coins' }) : { error: { message: 'not connected' } }), 'Coins are set up', types.reload);
  const patchCoin = (v: boolean) => run(async () => (client && coin ? client.from('token_types').update({ earnable: v }).eq('id', coin.id) : { error: { message: 'not connected' } }), 'Saved', types.reload);
  const addRule = async () => {
    if (!client) return;
    const n = Number(coins);
    const dailyCap = cap.trim() === '' ? null : Number(cap);
    if (!Number.isInteger(n) || n < 1 || n > 100000) return;
    const ok = await run(async () => client.from('reward_rules').insert({ action, audience, coins: n, once_per_user: once, daily_cap: dailyCap }), 'Rule added', rules.reload);
    if (ok) { setCoins(''); setCap(''); setOnce(false); }
  };
  const patchRule = (id: string, change: Partial<Pick<Rule, 'active' | 'once_per_user'>>) =>
    run(async () => (client ? client.from('reward_rules').update(change).eq('id', id) : { error: { message: 'not connected' } }), 'Saved', rules.reload);
  const removeRule = (id: string) => run(async () => (client ? client.from('reward_rules').delete().eq('id', id) : { error: { message: 'not connected' } }), 'Rule removed', rules.reload);

  const capValid = cap.trim() === '' || (Number.isInteger(Number(cap)) && Number(cap) >= 1);
  return (
    <Shell area="master" title="Rewards">
      <Card>
        <H2>Coins</H2>
        <Muted>Rewards stay off until the coin type exists and a rule is active. During beta coins have no money value.</Muted>
        {types.error ? <Notice kind="error">{types.error}</Notice> : null}
        {coin ? <Switch label={coin.earnable ? 'People can earn coins' : 'Earning is paused'} value={coin.earnable} disabled={busy} onChange={(v) => { void patchCoin(v); }} /> : <Row><Button label="Set up coins" onClick={() => { void createCoin(); }} disabled={busy || types.loading} /></Row>}
      </Card>
      <Card>
        <H2>Reward rules</H2>
        <Muted>One active rule per action and audience. "Max per day" is how many times one person can be rewarded in a day.</Muted>
        {rules.error ? <Notice kind="error">{rules.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Table
          head={['When', 'Who', 'Coins', 'Max per day', 'Once only', 'Active', '']}
          empty="No rules yet."
          loading={rules.loading}
          rows={(rules.data ?? []).map((r) => [
            actionLabel(r.action), r.audience === 'vendor' ? 'Provider' : r.audience === 'customer' ? 'Customer' : r.audience, String(r.coins), r.daily_cap === null ? 'No limit' : String(r.daily_cap),
            <Switch key={`o${r.id}`} label={r.once_per_user ? 'Yes' : 'No'} value={r.once_per_user} disabled={busy} onChange={(v) => { void patchRule(r.id, { once_per_user: v }); }} />,
            <Switch key={`a${r.id}`} label={r.active ? 'On' : 'Off'} value={r.active} disabled={busy} onChange={(v) => { void patchRule(r.id, { active: v }); }} />,
            <Button key={`d${r.id}`} label="Remove" variant="secondary" disabled={busy} onClick={() => { void removeRule(r.id); }} />,
          ])}
        />
        <Row>
          <Select label="When" value={action} onChange={setAction} options={ACTIONS} />
          <Select label="Who gets coins" value={audience} onChange={setAudience} options={AUDIENCES} />
          <Field label="Coins" value={coins} onChange={setCoins} inputMode="numeric" maxLength={6} />
          <Field label="Max per day (optional)" value={cap} onChange={setCap} inputMode="numeric" maxLength={4} />
        </Row>
        <Switch label={once ? 'Only the first time per person' : 'Every time'} value={once} onChange={setOnce} />
        <Row><Button label="Add rule" onClick={() => { void addRule(); }} disabled={busy || !coin || !(Number(coins) >= 1) || !capValid} /></Row>
      </Card>
    </Shell>
  );
}
