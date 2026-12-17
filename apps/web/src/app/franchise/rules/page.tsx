"use client";
import { useEffect, useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, Muted, Notice, Row, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useFranchisePick } from '../../../lib/useFranchisePick';
import { useAction, useLoad } from '../../../lib/useLoad';

type Rules = { reschedule_window_minutes: number; no_show_grace_minutes: number; late_cancel_minutes: number };
type Strike = { id: string; vendor_id: string; kind: string; created_at: string };
const KIND: Record<string, string> = { no_show: 'Did not show up', late_cancel: 'Cancelled late', vendor_cancel: 'Cancelled' };

/** Order rules for one franchise (how late a customer may reschedule, how long to wait before reporting a no-show, what counts as a late cancel) and the strikes that were given. */
export default function OrderRules() {
  const client = getClient();
  const { franchiseId, picker } = useFranchisePick();
  const { busy, message, run } = useAction();
  const rules = useLoad<Rules>(async () => (client && franchiseId ? client.from('franchises').select('reschedule_window_minutes, no_show_grace_minutes, late_cancel_minutes').eq('id', franchiseId).single() : { data: null, error: null }), franchiseId !== null, franchiseId);
  const strikes = useLoad<Strike[]>(async () => (client && franchiseId ? client.from('vendor_strikes').select('id, vendor_id, kind, created_at').eq('franchise_id', franchiseId).eq('voided', false).order('created_at', { ascending: false }).limit(50) : { data: null, error: null }), franchiseId !== null, franchiseId);
  const [reschedule, setReschedule] = useState('');
  const [grace, setGrace] = useState('');
  const [late, setLate] = useState('');
  useEffect(() => {
    if (!rules.data) return;
    setReschedule(String(rules.data.reschedule_window_minutes)); setGrace(String(rules.data.no_show_grace_minutes)); setLate(String(rules.data.late_cancel_minutes));
  }, [rules.data]);

  const a = Number(reschedule); const b = Number(grace); const c = Number(late);
  const valid = Number.isInteger(a) && a >= 0 && a <= 1440 && Number.isInteger(b) && b >= 5 && b <= 240 && Number.isInteger(c) && c >= 0 && c <= 2880;
  const save = () => run(async () => (client && franchiseId ? client.rpc('set_order_rules', { p_franchise: franchiseId, p_reschedule: a, p_grace: b, p_late: c }) : { error: { message: 'not connected' } }), 'Rules saved', rules.reload);
  const voidStrike = (id: string) => run(async () => (client ? client.rpc('void_strike', { p_strike: id }) : { error: { message: 'not connected' } }), 'Strike removed', strikes.reload);

  return (
    <Shell area="franchise" title="Order rules">
      {picker}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <Card title="Rules for this franchise">
        <Muted>All times are in minutes. They apply to new decisions straight away.</Muted>
        {rules.error ? <Notice kind="error">{rules.error}</Notice> : null}
        <Row>
          <Field kind="integer" label="Customer may reschedule up to (0 to 1440) minutes before" value={reschedule} onChange={setReschedule} inputMode="numeric" maxLength={4} />
          <Field kind="integer" label="Wait before reporting a no-show (5 to 240)" value={grace} onChange={setGrace} inputMode="numeric" maxLength={3} />
          <Field kind="integer" label="A cancel this close to the start is late (0 to 2880)" value={late} onChange={setLate} inputMode="numeric" maxLength={4} />
        </Row>
        <Row><Button label="Save rules" disabled={busy || !valid || !franchiseId} onClick={() => { void save(); }} /></Row>
      </Card>
      <Card title="Strikes against vendors">
        <Muted>Strikes lower a vendor's reliability score. Remove one if it was unfair.</Muted>
        {strikes.error ? <Notice kind="error">{strikes.error}</Notice> : null}
        <Table head={['Vendor', 'What', 'When', '']} empty="No strikes." loading={strikes.loading}
          rows={(strikes.data ?? []).map((s) => [s.vendor_id.slice(0, 8), KIND[s.kind] ?? s.kind, new Date(s.created_at).toLocaleString(), <Button key={s.id} label="Remove strike" variant="secondary" disabled={busy} onClick={() => { void voidStrike(s.id); }} />])} />
      </Card>
    </Shell>
  );
}
