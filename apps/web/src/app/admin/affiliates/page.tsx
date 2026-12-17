'use client';
import { useEffect, useState } from 'react';
import { spacing } from '@lelelolo/tokens';
import { currencyLabel, minorToPlain, parseMoney, formatMoney } from '@lelelolo/types';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, Muted, Notice, Row, Select, Switch, Table } from '../../../components/ui';
import { bpsToPercent, percentToBps } from '../../../lib/access';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Affiliate = { id: string; code: string; approved: boolean; commission_bps: number; franchise_id: string };
type Commission = { id: string; affiliate_id: string; amount_minor: number; status: 'pending' | 'approved' | 'paid' | 'void'; source: string; created_at: string; approve_after: string | null; rate_bps: number | null; payout_id: string | null };
type Referral = { affiliate_id: string; referred_user_id: string | null; referred_franchise_id: string | null };
type Profile = { id: string; display_name: string | null; phone: string | null };
type Settings = { refund_window_days: number; withholding_bps: number; min_payout_minor: number; link_base_url: string | null; daily_signup_flag: number; auto_payouts: boolean };
type Readiness = { auto_payouts: boolean; blocked: { affiliate_id: string; amount_minor: number; reason: 'no_details' | 'flagged' }[] };
type Plan = { id: string; name: string };
type PlanRate = { fee_plan_id: string; commission_bps: number; months: number | null };
type Franchise = { id: string; name: string };
type Payout = { id: string; affiliate_id: string; period: string; gross_minor: number; withholding_minor: number; net_minor: number; status: 'due' | 'paid'; reference: string | null; paid_at: string | null };
type Details = { affiliate_id: string; method: 'promptpay' | 'bank'; account_name: string; account_number: string; bank_name: string | null; tax_id: string | null };
type Flag = { id: string; affiliate_id: string; reason: string; detail: string | null; created_at: string; resolved_at: string | null };

const none = { data: null, error: { message: 'not connected' } };
const sum = (list: readonly Commission[], status: Commission['status']) => list.filter((c) => c.status === status).reduce((t, c) => t + c.amount_minor, 0);
const thisMonth = () => new Date().toISOString().slice(0, 7);
const wholeIn = (s: string, min: number, max: number) => s.trim() !== '' && Number.isInteger(Number(s)) && Number(s) >= min && Number(s) <= max;
/** CSV cell: quoted, inner quotes doubled, and a leading = + - @ neutralised so a spreadsheet never runs it as a formula. */
const cell = (v: string | number | null) => { const s = v === null ? '' : String(v); return `"${(/^[=+\-@]/.test(s) ? `'${s}` : s).replace(/"/g, '""')}"`; };

const Rate = ({ affiliate, onSave, busy }: { affiliate: Affiliate; onSave: (bps: number) => void; busy: boolean }) => {
  const [text, setText] = useState(String(affiliate.commission_bps / 100));
  const bps = percentToBps(text);
  return (
    <Row>
      <Field kind="percent" label="Own rate %" value={text} onChange={setText} inputMode="decimal" maxLength={5} />
      <Button label={affiliate.approved ? 'Save rate' : 'Approve'} onClick={() => { if (bps !== null) onSave(bps); }} disabled={busy || bps === null} />
    </Row>
  );
};

const PlanRateRow = ({ plan, rate, busy, onSave, onRemove }: { plan: Plan; rate: PlanRate | undefined; busy: boolean; onSave: (bps: number, months: number | null) => void; onRemove: () => void }) => {
  const [pct, setPct] = useState(rate ? String(rate.commission_bps / 100) : '');
  const [months, setMonths] = useState(rate?.months ? String(rate.months) : '');
  const bps = percentToBps(pct);
  const monthsOk = months.trim() === '' || wholeIn(months, 1, 120);
  return (
    <Row>
      <strong style={{ minWidth: 120 }}>{plan.name}</strong>
      <Field kind="percent" label="Commission %" value={pct} onChange={setPct} inputMode="decimal" maxLength={5} />
      <Field kind="integer" label="For months (empty = always)" value={months} onChange={setMonths} inputMode="numeric" maxLength={3} />
      <Button label="Save" disabled={busy || bps === null || !monthsOk} onClick={() => { if (bps !== null) onSave(bps, months.trim() === '' ? null : Number(months)); }} />
      {rate ? <Button label="Remove" variant="secondary" disabled={busy} onClick={onRemove} /> : null}
    </Row>
  );
};

const PayRow = ({ busy, onPay, label = 'Mark paid' }: { busy: boolean; onPay: (reference: string) => void; label?: string }) => {
  const [ref, setRef] = useState('');
  return <Row><Field label="Transfer reference" value={ref} onChange={setRef} maxLength={80} /><Button label={label} disabled={busy || ref.trim() === ''} onClick={() => onPay(ref)} /></Row>;
};

export default function Affiliates() {
  const client = getClient();
  const { busy, message, run } = useAction();
  const aff = useLoad<Affiliate[]>(async () => (client ? client.from('affiliates').select('id, code, approved, commission_bps, franchise_id').order('created_at', { ascending: false }) : none));
  const com = useLoad<Commission[]>(async () => (client ? client.from('affiliate_commissions').select('id, affiliate_id, amount_minor, status, source, created_at, approve_after, rate_bps, payout_id').order('created_at', { ascending: false }).limit(500) : none));
  const refs = useLoad<Referral[]>(async () => (client ? client.from('referrals').select('affiliate_id, referred_user_id, referred_franchise_id').limit(2000) : none));
  const people = useLoad<Profile[]>(async () => (client ? client.from('profiles').select('id, display_name, phone').limit(2000) : none));
  const settings = useLoad<Settings>(async () => (client ? client.from('affiliate_settings').select('refund_window_days, withholding_bps, min_payout_minor, link_base_url, daily_signup_flag, auto_payouts').single() : none));
  const plans = useLoad<Plan[]>(async () => (client ? client.from('fee_plans').select('id, name').order('name') : none));
  const planRates = useLoad<PlanRate[]>(async () => (client ? client.from('affiliate_plan_rates').select('fee_plan_id, commission_bps, months') : none));
  const franchises = useLoad<Franchise[]>(async () => (client ? client.from('franchises').select('id, name').eq('is_master', false).order('name') : none));
  const payouts = useLoad<Payout[]>(async () => (client ? client.from('affiliate_payouts').select('id, affiliate_id, period, gross_minor, withholding_minor, net_minor, status, reference, paid_at').order('period', { ascending: false }).limit(500) : none));
  const details = useLoad<Details[]>(async () => (client ? client.from('affiliate_payout_details').select('affiliate_id, method, account_name, account_number, bank_name, tax_id') : none));
  const flags = useLoad<Flag[]>(async () => (client ? client.from('affiliate_flags').select('id, affiliate_id, reason, detail, created_at, resolved_at').is('resolved_at', null).order('created_at', { ascending: false }) : none));
  const readiness = useLoad<Readiness>(async () => (client ? client.rpc('get_payout_readiness') as unknown as PromiseLike<{ data: Readiness | null; error: { message: string } | null }> : none));
  const reloadMoney = async () => { await Promise.all([aff.reload(), com.reload(), payouts.reload(), readiness.reload()]); };
  const nameOf = (id: string | null) => { if (!id) return ''; const p = people.data?.find((x) => x.id === id); return p?.display_name || p?.phone || id.slice(0, 8); };
  const franchiseName = (id: string | null) => franchises.data?.find((f) => f.id === id)?.name ?? (id ? id.slice(0, 8) : '');

  // ----- Settings -----
  const [win, setWin] = useState('');
  const [tax, setTax] = useState('');
  const [minPay, setMinPay] = useState('');
  const [site, setSite] = useState('');
  const [flagAt, setFlagAt] = useState('');
  useEffect(() => {
    const s = settings.data;
    if (!s) return;
    setWin(String(s.refund_window_days)); setTax(String(s.withholding_bps / 100)); setMinPay(minorToPlain(s.min_payout_minor)); setSite(s.link_base_url ?? ''); setFlagAt(String(s.daily_signup_flag));
  }, [settings.data]);
  const taxBps = percentToBps(tax);
  const minPayMinor = parseMoney(minPay);
  const siteOk = site.trim() === '' || /^https:\/\/[^\s/]+(\/\S*)?$/.test(site.trim());
  const settingsOk = wholeIn(win, 0, 90) && taxBps !== null && minPayMinor !== null && siteOk && wholeIn(flagAt, 1, 1000);
  const saveSettings = () => run(async () => (client && taxBps !== null && minPayMinor !== null ? client.rpc('set_affiliate_settings', { p_refund_window_days: Number(win), p_withholding_bps: taxBps, p_min_payout_minor: minPayMinor, p_link_base_url: site.trim() || null, p_daily_signup_flag: Number(flagAt) }) : none), 'Settings saved', settings.reload);

  // ----- Plan rates, approvals, franchise referrals -----
  const savePlanRate = (planId: string, bps: number, months: number | null) => run(async () => (client ? client.from('affiliate_plan_rates').upsert({ fee_plan_id: planId, commission_bps: bps, months, updated_at: new Date().toISOString() }) : none), 'Plan rate saved', planRates.reload);
  const removePlanRate = (planId: string) => run(async () => (client ? client.from('affiliate_plan_rates').delete().eq('fee_plan_id', planId) : none), 'Plan rate removed', planRates.reload);
  const approve = (id: string, bps: number) => run(async () => (client ? client.rpc('approve_affiliate', { p_affiliate: id, p_bps: bps }) : none), 'Saved', reloadMoney);
  const approveNow = (id: string) => run(async () => (client ? client.rpc('approve_commissions', { p_affiliate: id }) : none), 'Waiting commissions approved', reloadMoney);
  const [linkFranchise, setLinkFranchise] = useState('');
  const [linkCode, setLinkCode] = useState('');
  const linkIt = async () => {
    const ok = await run(async () => (client ? client.rpc('link_franchise_referral', { p_franchise: linkFranchise, p_code: linkCode }) : none), 'Franchise linked to the affiliate', refs.reload);
    if (ok) { setLinkFranchise(''); setLinkCode(''); }
  };

  // ----- Recording a payment -----
  const [target, setTarget] = useState('');
  const [payPlan, setPayPlan] = useState('');
  const [payment, setPayment] = useState('');
  const [source, setSource] = useState('');
  const record = async () => {
    const minor = parseMoney(payment);
    if (!client || minor === null || !target) return;
    const [kind, id] = target.split(':');
    const fn = kind === 'f' ? 'record_franchise_commission' : 'record_commission';
    const args = kind === 'f' ? { p_franchise: id, p_payment_minor: minor, p_source: source, p_fee_plan: payPlan || null } : { p_referred: id, p_payment_minor: minor, p_source: source, p_fee_plan: payPlan || null };
    const ok = await run(async () => client.rpc(fn, args), 'Recorded. Nothing is added when nobody referred them, the rate is 0 or the plan\'s months are over', reloadMoney);
    if (ok) { setPayment(''); setSource(''); }
  };

  // ----- Payouts -----
  const [period, setPeriod] = useState(thisMonth());
  const makePayouts = () => run(async () => (client ? client.rpc('create_affiliate_payouts', { p_period: period }) : none), 'Payouts made for approved commissions', reloadMoney);
  const markPaid = (id: string, reference: string) => run(async () => (client ? client.rpc('mark_affiliate_payout_paid', { p_payout: id, p_reference: reference }) : none), 'Payout recorded as paid', reloadMoney);
  const setAuto = (on: boolean) => run(async () => (client ? client.rpc('set_auto_payouts', { p_on: on }) : none), on ? 'Automatic payouts are on' : 'Automatic payouts are paused', async () => { await Promise.all([settings.reload(), readiness.reload()]); });
  const markAllPaid = (reference: string) => run(async () => (client ? client.rpc('mark_all_affiliate_payouts_paid', { p_reference: reference }) : none), 'Every due payout is marked paid and the affiliates are told', reloadMoney);
  const due = (payouts.data ?? []).filter((p) => p.status === 'due');
  const detailsOf = (id: string) => details.data?.find((d) => d.affiliate_id === id);
  const downloadCsv = () => {
    const head = ['Month', 'Affiliate', 'Code', 'Commission', 'Tax withheld', 'To pay', 'Method', 'Account name', 'Account number', 'Bank', 'Tax ID'];
    const rows = due.map((p) => {
      const d = detailsOf(p.affiliate_id);
      return [p.period, nameOf(p.affiliate_id), aff.data?.find((a) => a.id === p.affiliate_id)?.code ?? '', minorToPlain(p.gross_minor), minorToPlain(p.withholding_minor), minorToPlain(p.net_minor), d?.method ?? 'missing', d?.account_name ?? '', d?.account_number ?? '', d?.bank_name ?? '', d?.tax_id ?? ''];
    });
    const csv = [head, ...rows].map((r) => r.map(cell).join(',')).join('\r\n');
    const url = URL.createObjectURL(new Blob([`﻿${csv}`], { type: 'text/csv;charset=utf-8' }));
    const a = document.createElement('a');
    a.href = url; a.download = `affiliate-payouts-${period}.csv`;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 0);
  };
  const settleFlag = (id: string) => run(async () => (client ? client.rpc('resolve_affiliate_flag', { p_flag: id }) : none), 'Flag settled', flags.reload);

  const list = aff.data ?? [];
  const commissions = com.data ?? [];
  const referredOptions = [
    { value: '', label: 'Choose…' },
    ...(refs.data ?? []).filter((r) => r.referred_user_id).map((r) => ({ value: `p:${r.referred_user_id}`, label: `Vendor ${nameOf(r.referred_user_id)} (by ${nameOf(r.affiliate_id)})` })),
    ...(refs.data ?? []).filter((r) => r.referred_franchise_id).map((r) => ({ value: `f:${r.referred_franchise_id}`, label: `Franchise ${franchiseName(r.referred_franchise_id)} (by ${nameOf(r.affiliate_id)})` })),
  ];
  return (
    <Shell area="master" title="Affiliates">
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <Card title="Settings">
        <Muted>Commission waits for the refund window, then is approved automatically and goes into the next monthly payout. Tax is withheld from each payout. Balances under the minimum wait for a later month. The website address is used for each affiliate's link (yoursite/a/CODE) and QR code.</Muted>
        {settings.error ? <Notice kind="error">{settings.error}</Notice> : null}
        <Row>
          <Field kind="integer" label="Refund window (days, 0 to 90)" value={win} onChange={setWin} inputMode="numeric" maxLength={2} />
          <Field kind="percent" label="Tax withheld %" value={tax} onChange={setTax} inputMode="decimal" maxLength={5} />
          <Field kind="money" label={`Minimum payout (${currencyLabel()})`} value={minPay} onChange={setMinPay} inputMode="decimal" maxLength={10} />
        </Row>
        <Row>
          <Field kind="url" label="Website address (https://…)" value={site} onChange={setSite} maxLength={200} />
          <Field kind="integer" label="Flag a code after this many sign-ups in a day" value={flagAt} onChange={setFlagAt} inputMode="numeric" maxLength={4} />
        </Row>
        <Row><Button label="Save settings" disabled={busy || !settingsOk} onClick={() => { void saveSettings(); }} /></Row>
      </Card>
      <Card title="Commission per fee plan">
        <Muted>When a referred vendor or franchise pays a plan listed here, its rate applies for the months set (counted from the sign-up). Other payments use the affiliate's own rate.</Muted>
        {(plans.data ?? []).length === 0 ? <Muted>No fee plans yet (see Fee plans).</Muted> : null}
        {(plans.data ?? []).map((p) => (
          <PlanRateRow key={`${p.id}-${planRates.data?.find((r) => r.fee_plan_id === p.id)?.commission_bps ?? 'x'}`} plan={p} rate={planRates.data?.find((r) => r.fee_plan_id === p.id)} busy={busy}
            onSave={(bps, months) => { void savePlanRate(p.id, bps, months); }} onRemove={() => { void removePlanRate(p.id); }} />
        ))}
      </Card>
      <Card title="Affiliates">
        <Muted>People apply in the app and get a code. The code works after you approve it.</Muted>
        {aff.error ? <Notice kind="error">{aff.error}</Notice> : null}
        <Table
          head={['Affiliate', 'Code', 'Referred', 'Own rate', 'Waiting', 'Approved', 'Paid', 'Payout details', 'Actions']}
          empty="No affiliates yet."
          loading={aff.loading || com.loading}
          rows={list.map((a) => {
            const mine = commissions.filter((c) => c.affiliate_id === a.id);
            const d = detailsOf(a.id);
            return [
              nameOf(a.id), a.approved ? a.code : `${a.code} (waiting)`, String((refs.data ?? []).filter((r) => r.affiliate_id === a.id).length),
              a.approved ? bpsToPercent(a.commission_bps) : '—', formatMoney(sum(mine, 'pending')), formatMoney(sum(mine, 'approved')), formatMoney(sum(mine, 'paid')),
              d ? `${d.method === 'bank' ? d.bank_name ?? 'Bank' : 'PromptPay'} · ${d.account_name}` : 'Missing',
              <div key={a.id} style={{ display: 'flex', flexDirection: 'column', gap: spacing.sm }}>
                <Rate affiliate={a} busy={busy} onSave={(bps) => { void approve(a.id, bps); }} />
                <Button label="Approve waiting now" variant="secondary" disabled={busy || sum(mine, 'pending') === 0} onClick={() => { void approveNow(a.id); }} />
              </div>,
            ];
          })}
        />
      </Card>
      <Card title="A new franchisee came through an affiliate">
        <Row>
          <Select label="Franchise" value={linkFranchise} onChange={setLinkFranchise} options={[{ value: '', label: 'Choose…' }, ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />
          <Field label="Affiliate code" value={linkCode} onChange={(v) => setLinkCode(v.toUpperCase())} maxLength={12} />
          <Button label="Link" disabled={busy || !linkFranchise || linkCode.trim().length < 6} onClick={() => { void linkIt(); }} />
        </Row>
      </Card>
      <Card title="Record a payment">
        <Muted>When a referred vendor or franchise pays, record it here. One commission per payment reference.</Muted>
        <Row>
          <Select label="Who paid" value={target} onChange={setTarget} options={referredOptions} />
          <Select label="Fee plan (optional)" value={payPlan} onChange={setPayPlan} options={[{ value: '', label: 'None (own rate)' }, ...(plans.data ?? []).map((p) => ({ value: p.id, label: p.name }))]} />
          <Field kind="money" label={`Payment (${currencyLabel()})`} value={payment} onChange={setPayment} inputMode="decimal" maxLength={10} />
          <Field label="Payment reference" value={source} onChange={setSource} placeholder="Invoice or transfer number" maxLength={60} />
        </Row>
        <Row><Button label="Record" onClick={() => { void record(); }} disabled={busy || !target || parseMoney(payment) === null || source.trim() === ''} /></Row>
      </Card>
      <Card title="Monthly payouts">
        <Muted>Payouts make themselves in the first week of each month for the month before: commissions past the refund window are approved, each ready affiliate gets one payout with tax withheld, and is told. Then you transfer each "To pay" amount outside the app and mark it paid. The CSV has the payout details and tax IDs for your accountant.</Muted>
        {payouts.error ? <Notice kind="error">{payouts.error}</Notice> : null}
        {readiness.error ? <Notice kind="error">{readiness.error}</Notice> : null}
        <Row><Switch label={settings.data?.auto_payouts === false ? 'Automatic payouts are paused' : 'Automatic payouts are on'} value={settings.data?.auto_payouts !== false} disabled={busy || !settings.data} onChange={(next) => { void setAuto(next); }} /></Row>
        {(readiness.data?.blocked ?? []).length > 0 ? (
          <Notice kind="error">
            Waiting for money but skipped by the automatic payouts: {(readiness.data?.blocked ?? []).map((b) => `${nameOf(b.affiliate_id)} (${formatMoney(b.amount_minor)}, ${b.reason === 'no_details' ? 'no payout details yet' : 'open flag'})`).join('; ')}.
          </Notice>
        ) : null}
        {due.length > 0 ? <PayRow busy={busy} onPay={(r) => { void markAllPaid(r); }} label={`Mark all ${due.length} due payouts paid`} /> : null}
        <Row>
          <Field label="Month (YYYY-MM)" value={period} onChange={setPeriod} maxLength={7} />
          <Button label="Make payouts" disabled={busy || !/^\d{4}-(0[1-9]|1[0-2])$/.test(period)} onClick={() => { void makePayouts(); }} />
          <Button label="Download due payouts (CSV)" variant="secondary" disabled={due.length === 0} onClick={downloadCsv} />
        </Row>
        <Table head={['Month', 'Affiliate', 'Commission', 'Tax', 'To pay', 'Status', '']} empty="No payouts yet." loading={payouts.loading}
          rows={(payouts.data ?? []).map((p) => [p.period, nameOf(p.affiliate_id), formatMoney(p.gross_minor), formatMoney(p.withholding_minor), formatMoney(p.net_minor),
            p.status === 'paid' ? `Paid ${p.paid_at ? new Date(p.paid_at).toLocaleDateString('en-GB') : ''} (${p.reference ?? ''})` : 'Due',
            p.status === 'due' ? <PayRow key={p.id} busy={busy} onPay={(r) => { void markPaid(p.id, r); }} /> : ''])} />
      </Card>
      <Card title="Flags">
        <Muted>A code that brings in more sign-ups in a day than the setting above. The sign-ups still count; look, then settle the flag.</Muted>
        <Table head={['When', 'Affiliate', 'Why', '']} empty="No open flags." loading={flags.loading}
          rows={(flags.data ?? []).map((f) => [new Date(f.created_at).toLocaleString('en-GB'), nameOf(f.affiliate_id), f.detail ?? f.reason, <Button key={f.id} label="Settle" variant="secondary" disabled={busy} onClick={() => { void settleFlag(f.id); }} />])} />
      </Card>
      <Card title="Recent commissions">
        {com.error ? <Notice kind="error">{com.error}</Notice> : null}
        <Table head={['Date', 'Affiliate', 'Reference', 'Rate', 'Amount', 'Status']} empty="No commissions yet." loading={com.loading}
          rows={commissions.slice(0, 50).map((c) => [new Date(c.created_at).toLocaleDateString('en-GB'), nameOf(c.affiliate_id), c.source, c.rate_bps === null ? '' : bpsToPercent(c.rate_bps), formatMoney(c.amount_minor),
            c.status === 'pending' && c.approve_after ? `Waiting until ${new Date(c.approve_after).toLocaleDateString('en-GB')}` : c.status])} />
      </Card>
    </Shell>
  );
}
