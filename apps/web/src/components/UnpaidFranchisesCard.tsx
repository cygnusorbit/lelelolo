'use client';
import { useEffect, useState } from 'react';
import { spacing } from '@lelelolo/tokens';
import { UnpaidFranchisesSchema, formatPlanPrice, unpaidRuleValid } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { Button, Card, Field, Muted, Notice, Row, Switch, Table } from './ui';

const STAGE = ['Fine', 'Notice sent', 'Warning', 'Extras paused', 'Approvals paused'] as const;
const wholeText = (s: string) => s.trim() !== '' && Number.isInteger(Number(s));

/** The Master's rule for franchises that do not pay their plan, and the franchises it is applied to now. Customers, orders and vendors are never affected. */
export const UnpaidFranchisesCard = () => {
  const client = getClient();
  const { busy, message, run } = useAction();
  const unpaid = useLoad(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    const { data, error } = await client.rpc('get_unpaid_franchises');
    if (error) return { data: null, error };
    const parsed = UnpaidFranchisesSchema.safeParse(data);
    return parsed.success ? { data: parsed.data, error: null } : { data: null, error: { message: 'The unpaid franchises could not be read.' } };
  });
  const [enabled, setEnabled] = useState(true);
  const [warn, setWarn] = useState('');
  const [limit, setLimit] = useState('');
  const [block, setBlock] = useState('');
  const [notes, setNotes] = useState<Record<string, string>>({});
  useEffect(() => {
    const d = unpaid.data;
    if (!d) return;
    setEnabled(d.enabled); setWarn(String(d.warn_days)); setLimit(String(d.limit_days)); setBlock(String(d.block_days));
  }, [unpaid.data]);

  const ok = wholeText(warn) && wholeText(limit) && wholeText(block) && unpaidRuleValid(Number(warn), Number(limit), Number(block));
  const save = () => run(async () => (client ? client.rpc('set_unpaid_rule', { p_enabled: enabled, p_warn: Number(warn), p_limit: Number(limit), p_block: Number(block) }) : { error: { message: 'not connected' } }),
    'Rule saved', unpaid.reload);
  const excuse = (id: string, on: boolean) => run(async () => (client ? client.rpc('set_unpaid_exception', { p_franchise: id, p_on: on, p_note: notes[id] ?? null }) : { error: { message: 'not connected' } }),
    on ? 'Franchise excused: nothing is paused for it' : 'Excuse removed', unpaid.reload);

  const rows = unpaid.data?.rows ?? [];
  return (
    <Card title="Unpaid franchises">
      <Muted>When a franchise's plan payment fails, the days count from the first failure. After the warning day it is warned; after the limit day its own branding and invitation campaigns pause; after the last day it also cannot approve new vendors. Paying brings everything back at once. Customers, orders and vendors are never affected. It only applies while billing is on.</Muted>
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      {unpaid.error ? <Notice kind="error">{unpaid.error}</Notice> : null}
      <Row><Switch label={enabled ? 'The rule is on' : 'The rule is off'} value={enabled} disabled={busy || !unpaid.data} onChange={setEnabled} /></Row>
      <Row>
        <Field kind="integer" label="Warn after (days)" value={warn} onChange={setWarn} inputMode="numeric" maxLength={3} />
        <Field kind="integer" label="Pause branding and campaigns after (days)" value={limit} onChange={setLimit} inputMode="numeric" maxLength={3} />
        <Field kind="integer" label="Pause approving vendors after (days)" value={block} onChange={setBlock} inputMode="numeric" maxLength={3} />
      </Row>
      {!ok && warn !== '' ? <Muted>Each day count must be later than the one before and at most 365.</Muted> : null}
      <Row><Button label="Save rule" disabled={busy || !ok || !unpaid.data} onClick={() => { void save(); }} /></Row>
      <Table
        head={['Franchise', 'Plan', 'Days unpaid', 'Owed', 'Where it is', 'Excuse']}
        empty="No franchise has an unpaid plan payment."
        loading={unpaid.loading}
        rows={rows.map((r) => [
          r.name, r.plan === 'white_label' ? 'White-label' : 'Standard', String(r.days), formatPlanPrice(r.amount_minor, r.currency.toUpperCase()),
          r.excused ? `Excused${r.note ? `: ${r.note}` : ''}` : STAGE[r.stage] ?? '',
          <div key={r.franchise_id} style={{ display: 'flex', flexDirection: 'column', gap: spacing.sm }}>
            {r.excused ? null : <Field label="Reason (optional)" value={notes[r.franchise_id] ?? ''} onChange={(v) => setNotes((n) => ({ ...n, [r.franchise_id]: v }))} maxLength={200} />}
            <Button label={r.excused ? 'Remove excuse' : 'Excuse this franchise'} variant="secondary" disabled={busy} onClick={() => { void excuse(r.franchise_id, !r.excused); }} />
          </div>,
        ])}
      />
    </Card>
  );
};
