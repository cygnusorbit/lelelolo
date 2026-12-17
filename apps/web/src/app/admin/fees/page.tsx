'use client';
import { useState } from 'react';
import { currencyLabel, parseMoney, formatMoney } from '@lelelolo/types';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, Muted, Notice, Row, Select, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Plan = { id: string; franchise_id: string | null; name: string; model: 'free' | 'subscription' | 'commission' | 'per_lead'; amount_minor: number };
type Franchise = { id: string; name: string };
const MODELS = [{ value: 'free', label: 'Free' }, { value: 'subscription', label: 'Monthly subscription' }, { value: 'commission', label: 'Commission' }, { value: 'per_lead', label: 'Per lead' }];
const modelLabel = (m: string) => MODELS.find((x) => x.value === m)?.label ?? m;

export default function Fees() {
  const client = getClient();
  const plans = useLoad<Plan[]>(async () => (client ? client.from('fee_plans').select('id, franchise_id, name, model, amount_minor').order('name') : { data: null, error: { message: 'not connected' } }));
  const franchises = useLoad<Franchise[]>(async () => (client ? client.from('franchises').select('id, name').eq('is_master', false).order('name') : { data: null, error: { message: 'not connected' } }));
  const [name, setName] = useState('');
  const [model, setModel] = useState('free');
  const [amount, setAmount] = useState('');
  const [scope, setScope] = useState('');
  const { busy, message, run } = useAction();
  const minor = model === 'free' ? 0 : parseMoney(amount);
  const scopeName = (id: string | null) => (id === null ? 'Everywhere' : franchises.data?.find((f) => f.id === id)?.name ?? '—');

  const add = async () => {
    if (!client || minor === null) return;
    const ok = await run(async () => client.from('fee_plans').insert({ name: name.trim(), model, amount_minor: minor, franchise_id: scope || null }), 'Plan added', plans.reload);
    if (ok) { setName(''); setAmount(''); }
  };

  return (
    <Shell area="master" title="Fee plans">
      <Card title="Vendor plans">
        <Muted>Everything is free during beta. Plans you add here are stored for later and are not charged yet.</Muted>
        {plans.error ? <Notice kind="error">{plans.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Table head={['Plan', 'Model', 'Amount', 'Where']} empty="No plans yet." loading={plans.loading} rows={(plans.data ?? []).map((p) => [p.name, modelLabel(p.model), p.model === 'free' ? '—' : formatMoney(p.amount_minor), scopeName(p.franchise_id)])} />
        <Row>
          <Field label="Plan name" value={name} onChange={setName} maxLength={60} />
          <Select label="Model" value={model} onChange={setModel} options={MODELS} />
          {model !== 'free' ? <Field kind="money" label={`Amount (${currencyLabel()})`} value={amount} onChange={setAmount} inputMode="decimal" maxLength={10} /> : null}
          <Select label="Where" value={scope} onChange={setScope} options={[{ value: '', label: 'Everywhere' }, ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />
          <Button label="Add plan" onClick={() => { void add(); }} disabled={busy || name.trim() === '' || minor === null} />
        </Row>
      </Card>
    </Shell>
  );
}
