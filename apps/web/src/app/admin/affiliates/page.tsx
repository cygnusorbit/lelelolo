'use client';
import { useState } from 'react';
import { bahtToMinor, formatBaht } from '@lelelolo/types';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, H2, Muted, Notice, Row, Select, Table } from '../../../components/ui';
import { bpsToPercent, percentToBps } from '../../../lib/access';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Affiliate = { id: string; code: string; approved: boolean; commission_bps: number; franchise_id: string };
type Commission = { id: string; affiliate_id: string; amount_minor: number; status: 'pending' | 'approved' | 'paid' | 'void'; source: string; created_at: string };
type Referral = { affiliate_id: string; referred_user_id: string };
type Profile = { id: string; display_name: string | null; phone: string | null };

const sum = (list: readonly Commission[], status: Commission['status']) => list.filter((c) => c.status === status).reduce((t, c) => t + c.amount_minor, 0);

const Rate = ({ affiliate, onSave, busy }: { affiliate: Affiliate; onSave: (percent: number) => void; busy: boolean }) => {
  const [text, setText] = useState(String(affiliate.commission_bps / 100));
  const bps = percentToBps(text);
  return (
    <Row>
      <div style={{ width: 90 }}><Field label="Rate %" value={text} onChange={setText} inputMode="decimal" maxLength={5} /></div>
      <Button label={affiliate.approved ? 'Save rate' : 'Approve'} onClick={() => { if (bps !== null) onSave(bps); }} disabled={busy || bps === null} />
    </Row>
  );
};

export default function Affiliates() {
  const client = getClient();
  const aff = useLoad<Affiliate[]>(async () => (client ? client.from('affiliates').select('id, code, approved, commission_bps, franchise_id').order('created_at', { ascending: false }) : { data: null, error: { message: 'not connected' } }));
  const com = useLoad<Commission[]>(async () => (client ? client.from('affiliate_commissions').select('id, affiliate_id, amount_minor, status, source, created_at').order('created_at', { ascending: false }).limit(500) : { data: null, error: { message: 'not connected' } }));
  const refs = useLoad<Referral[]>(async () => (client ? client.from('referrals').select('affiliate_id, referred_user_id').limit(2000) : { data: null, error: { message: 'not connected' } }));
  const people = useLoad<Profile[]>(async () => (client ? client.from('profiles').select('id, display_name, phone').limit(2000) : { data: null, error: { message: 'not connected' } }));
  const { busy, message, run } = useAction();
  const reloadAll = async () => { await Promise.all([aff.reload(), com.reload()]); };
  const nameOf = (id: string) => { const p = people.data?.find((x) => x.id === id); return p?.display_name || p?.phone || id.slice(0, 8); };

  const [payment, setPayment] = useState('');
  const [source, setSource] = useState('');
  const [referred, setReferred] = useState('');

  const approve = (id: string, bps: number) => run(async () => (client ? client.rpc('approve_affiliate', { p_affiliate: id, p_bps: bps }) : { error: { message: 'not connected' } }), 'Saved', reloadAll);
  const bulk = (fn: 'approve_commissions' | 'mark_commissions_paid', id: string, done: string) => run(async () => (client ? client.rpc(fn, { p_affiliate: id }) : { error: { message: 'not connected' } }), done, reloadAll);
  const record = async () => {
    const minor = bahtToMinor(payment);
    if (!client || minor === null || !referred) return;
    const ok = await run(async () => client.rpc('record_commission', { p_referred: referred, p_payment_minor: minor, p_source: source }), 'Recorded. Nothing is added when the provider was not referred or the rate is 0', reloadAll);
    if (ok) { setPayment(''); setSource(''); }
  };

  const list = aff.data ?? [];
  const commissions = com.data ?? [];
  return (
    <Shell area="master" title="Affiliates">
      <Card>
        <H2>Affiliates</H2>
        <Muted>People apply in the app and get a code. A code works only after you approve it and set a rate (0 to 20%). Providers who sign up with a code are linked to that affiliate. Commission is earned when those providers pay a subscription: pending, then approved after the refund window, then paid by you outside the app.</Muted>
        {aff.error ? <Notice kind="error">{aff.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Table
          head={['Affiliate', 'Code', 'Referred', 'Rate', 'Pending', 'Approved', 'Paid', 'Actions']}
          empty="No affiliates yet."
          loading={aff.loading || com.loading}
          rows={list.map((a) => {
            const mine = commissions.filter((c) => c.affiliate_id === a.id);
            return [
              nameOf(a.id), a.approved ? a.code : `${a.code} (waiting)`, String((refs.data ?? []).filter((r) => r.affiliate_id === a.id).length),
              a.approved ? bpsToPercent(a.commission_bps) : '—', formatBaht(sum(mine, 'pending')), formatBaht(sum(mine, 'approved')), formatBaht(sum(mine, 'paid')),
              <div key={a.id} style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                <Rate affiliate={a} busy={busy} onSave={(bps) => { void approve(a.id, bps); }} />
                <Row>
                  <Button label="Approve pending" variant="secondary" disabled={busy || sum(mine, 'pending') === 0} onClick={() => { void bulk('approve_commissions', a.id, 'Pending commissions approved'); }} />
                  <Button label="Mark approved as paid" variant="secondary" disabled={busy || sum(mine, 'approved') === 0} onClick={() => { void bulk('mark_commissions_paid', a.id, 'Recorded as paid'); }} />
                </Row>
              </div>,
            ];
          })}
        />
      </Card>
      <Card>
        <H2>Record a subscription payment</H2>
        <Muted>When a referred provider pays, record it here. The commission is the payment times the affiliate's rate, once per payment reference.</Muted>
        <Row>
          <Select label="Referred provider who paid" value={referred} onChange={setReferred} options={[{ value: '', label: 'Choose…' }, ...(refs.data ?? []).map((r) => ({ value: r.referred_user_id, label: `${nameOf(r.referred_user_id)} (referred by ${nameOf(r.affiliate_id)})` }))]} />
          <Field label="Payment in baht" value={payment} onChange={setPayment} inputMode="decimal" maxLength={10} />
          <Field label="Payment reference" value={source} onChange={setSource} placeholder="Invoice or transfer number" maxLength={60} />
          <Button label="Record" onClick={() => { void record(); }} disabled={busy || !referred || bahtToMinor(payment) === null || source.trim() === ''} />
        </Row>
      </Card>
      <Card>
        <H2>Recent commissions</H2>
        {com.error ? <Notice kind="error">{com.error}</Notice> : null}
        <Table head={['Date', 'Affiliate', 'Reference', 'Amount', 'Status']} empty="No commissions yet." loading={com.loading} rows={commissions.slice(0, 50).map((c) => [new Date(c.created_at).toLocaleDateString('en-GB'), nameOf(c.affiliate_id), c.source, formatBaht(c.amount_minor), c.status])} />
      </Card>
    </Shell>
  );
}
