"""Phase 13: admin website pages (moderation, most wanted, order rules and strikes) and richer reward rules.
Follows: apps/web pages (Shell, ui.tsx, useLoad/useAction, getClient) and apps/web/src/app/admin/rewards/page.tsx.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_67_admin-pages.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("2026-12-11_67_admin-pages")
W = "apps/web/src"

p.create(f"{W}/lib/useFranchisePick.tsx", r''''use client';
import { useState, type ReactNode } from 'react';
import { Select } from '../components/ui';
import { getClient } from './supabase';
import { useLoad } from './useLoad';
import { useSession } from './useSession';

type Franchise = { id: string; name: string; is_master: boolean };

/** Which franchise a page is about: staff get their own, the master picks one. The picker is ready to drop into the page. */
export const useFranchisePick = (): { role: string | null; franchiseId: string | null; picker: ReactNode } => {
  const session = useSession();
  const client = getClient();
  const role = session.status === 'signed_in' ? session.profile?.role ?? null : null;
  const own = session.status === 'signed_in' ? session.profile?.franchise_id ?? null : null;
  const list = useLoad<Franchise[]>(async () => (client ? client.from('franchises').select('id, name, is_master').order('name') : { data: null, error: { message: 'not connected' } }), role === 'master');
  const [picked, setPicked] = useState('');
  const franchiseId = role === 'master' ? (picked || list.data?.find((f) => !f.is_master)?.id || null) : own;
  const picker = role === 'master'
    ? <Select label="Franchise" value={franchiseId ?? ''} onChange={setPicked} options={(list.data ?? []).filter((f) => !f.is_master).map((f) => ({ value: f.id, label: f.name }))} />
    : null;
  return { role, franchiseId, picker };
};
''')

p.create(f"{W}/app/franchise/moderation/page.tsx", r'''"use client";
import { useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, H2, Muted, Notice, Row, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';
import { useSession } from '../../../lib/useSession';

type Report = { id: string; target_type: string; reason: string; note: string | null; created_at: string };
type Feedback = { id: string; kind: string; message: string; screen: string | null; app: string | null; created_at: string };
type Dispute = { id: string; order_id: string; reason: string; created_at: string };
type Flag = { id: string; user_id: string; reason: string; detail: string | null; created_at: string };
type Deletion = { user_id: string; requested_at: string };

const when = (iso: string): string => new Date(iso).toLocaleString();
const FLAG_REASON: Record<string, string> = { daily_limit: 'Too many rewards in a day', repeat_invites: 'Many invites in a day', manual: 'Reversed by an admin' };
const none = { data: null, error: { message: 'not connected' } } as const;

/** One place for everything people reported: content reports, feedback and support, disputes, reward flags and (Master) deletion requests. */
export default function Moderation() {
  const client = getClient();
  const session = useSession();
  const isMaster = session.status === 'signed_in' && session.profile?.role === 'master';
  const [note, setNote] = useState('');
  const { busy, message, run } = useAction();
  const reports = useLoad<Report[]>(async () => (client ? client.from('content_reports').select('id, target_type, reason, note, created_at').eq('status', 'open').order('created_at').limit(50) : none));
  const feedback = useLoad<Feedback[]>(async () => (client ? client.from('feedback_messages').select('id, kind, message, screen, app, created_at').eq('status', 'open').order('created_at').limit(50) : none));
  const disputes = useLoad<Dispute[]>(async () => (client ? client.from('order_disputes').select('id, order_id, reason, created_at').eq('status', 'open').order('created_at').limit(50) : none));
  const flags = useLoad<Flag[]>(async () => (client ? client.from('reward_flags').select('id, user_id, reason, detail, created_at').is('resolved_at', null).order('created_at').limit(50) : none));
  const deletions = useLoad<Deletion[]>(async () => (client ? client.from('deletion_requests').select('user_id, requested_at').eq('status', 'requested').order('requested_at').limit(50) : none), isMaster);

  const rpc = (fn: string, args: Record<string, unknown>, okText: string, after: () => Promise<void>) =>
    run(async () => (client ? client.rpc(fn, args) : { error: { message: 'not connected' } }), okText, after);

  return (
    <Shell area="franchise" title="Moderation">
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}

      <Card>
        <H2>Reported content</H2>
        <Muted>Reports about people, services and messages. "Act" means you took action; "Dismiss" means nothing was wrong.</Muted>
        {reports.error ? <Notice kind="error">{reports.error}</Notice> : null}
        <Table head={['What', 'Why', 'Note', 'Reported', '']} empty="Nothing to review." loading={reports.loading}
          rows={(reports.data ?? []).map((r) => [r.target_type, r.reason, r.note ?? '', when(r.created_at),
            <Row key={r.id}>
              <Button label="Act" disabled={busy} onClick={() => { void rpc('resolve_content_report', { p_report: r.id, p_action: 'actioned' }, 'Marked as acted on', reports.reload); }} />
              <Button label="Dismiss" variant="secondary" disabled={busy} onClick={() => { void rpc('resolve_content_report', { p_report: r.id, p_action: 'dismissed' }, 'Dismissed', reports.reload); }} />
            </Row>])} />
      </Card>

      <Card>
        <H2>Feedback and support</H2>
        {feedback.error ? <Notice kind="error">{feedback.error}</Notice> : null}
        <Table head={['Type', 'Message', 'Where', 'Sent', '']} empty="Inbox is empty." loading={feedback.loading}
          rows={(feedback.data ?? []).map((f) => [f.kind, f.message, [f.app, f.screen].filter(Boolean).join(' / '), when(f.created_at),
            <Button key={f.id} label="Close" variant="secondary" disabled={busy} onClick={() => { void rpc('close_feedback', { p_id: f.id }, 'Closed', feedback.reload); }} />])} />
      </Card>

      <Card>
        <H2>Order disputes</H2>
        <Muted>While a dispute is open the rewards for that order stay on hold. Decide whether the rewards stand or are taken back.</Muted>
        <Field label="Note for the record (optional)" value={note} onChange={setNote} maxLength={500} />
        {disputes.error ? <Notice kind="error">{disputes.error}</Notice> : null}
        <Table head={['Order', 'What happened', 'Opened', '']} empty="No open disputes." loading={disputes.loading}
          rows={(disputes.data ?? []).map((d) => [d.order_id.slice(0, 8), d.reason, when(d.created_at),
            <Row key={d.id}>
              <Button label="Rewards stand" disabled={busy} onClick={() => { void rpc('resolve_dispute', { p_dispute: d.id, p_note: note.trim() === '' ? null : note.trim(), p_reverse_rewards: false }, 'Dispute closed', disputes.reload); }} />
              <Button label="Take rewards back" variant="secondary" disabled={busy} onClick={() => { void rpc('resolve_dispute', { p_dispute: d.id, p_note: note.trim() === '' ? null : note.trim(), p_reverse_rewards: true }, 'Dispute closed, rewards taken back', disputes.reload); }} />
            </Row>])} />
      </Card>

      <Card>
        <H2>Reward flags</H2>
        <Muted>Raised automatically when someone hits the daily reward limit or sends many invites.</Muted>
        {flags.error ? <Notice kind="error">{flags.error}</Notice> : null}
        <Table head={['Person', 'Why', 'Detail', 'When', '']} empty="No flags." loading={flags.loading}
          rows={(flags.data ?? []).map((f) => [f.user_id.slice(0, 8), FLAG_REASON[f.reason] ?? f.reason, f.detail ?? '', when(f.created_at),
            <Button key={f.id} label="Mark as checked" variant="secondary" disabled={busy} onClick={() => { void rpc('resolve_reward_flag', { p_flag: f.id }, 'Flag cleared', flags.reload); }} />])} />
      </Card>

      {isMaster ? (
        <Card>
          <H2>Account deletion requests</H2>
          <Muted>The shop is already hidden. Remove the sign-in account in the Supabase dashboard, then mark the request as done here.</Muted>
          {deletions.error ? <Notice kind="error">{deletions.error}</Notice> : null}
          <Table head={['Person', 'Asked', '']} empty="No requests." loading={deletions.loading}
            rows={(deletions.data ?? []).map((d) => [d.user_id.slice(0, 8), when(d.requested_at),
              <Row key={d.user_id}>
                <Button label="Mark as done" disabled={busy} onClick={() => { void rpc('handle_deletion_request', { p_user: d.user_id, p_status: 'done' }, 'Marked as done', deletions.reload); }} />
                <Button label="Decline" variant="secondary" disabled={busy} onClick={() => { void rpc('handle_deletion_request', { p_user: d.user_id, p_status: 'cancelled' }, 'Declined', deletions.reload); }} />
              </Row>])} />
        </Card>
      ) : null}
    </Shell>
  );
}
''')

p.create(f"{W}/app/franchise/demand/page.tsx", r'''"use client";
import { useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Card, H2, Muted, Notice, Select, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useFranchisePick } from '../../../lib/useFranchisePick';
import { useLoad } from '../../../lib/useLoad';

type Wanted = { category_id: string | null; category_name: string | null; term: string | null; searches: number };
const DAYS = [{ value: '7', label: 'Last 7 days' }, { value: '30', label: 'Last 30 days' }, { value: '90', label: 'Last 90 days' }];

/** "Most wanted": what people looked for in the app and found nobody. No person and no place is stored, so this is by service kind only. */
export default function Demand() {
  const client = getClient();
  const { franchiseId, picker } = useFranchisePick();
  const [days, setDays] = useState('30');
  const rows = useLoad<Wanted[]>(async () => (client && franchiseId ? client.rpc('most_wanted', { p_franchise: franchiseId, p_days: Number(days) }) : { data: null, error: null }), franchiseId !== null, `${franchiseId}-${days}`);
  return (
    <Shell area="franchise" title="Most wanted services">
      {picker}
      <Select label="Period" value={days} onChange={setDays} options={DAYS} />
      <Card>
        <H2>Looked for, nobody offered</H2>
        <Muted>Recruit providers for the top lines first. Each search counts once per visit to an empty result.</Muted>
        {rows.error ? <Notice kind="error">{rows.error}</Notice> : null}
        <Table head={['Service', 'Searches']} empty="No gaps recorded yet." loading={rows.loading}
          rows={(rows.data ?? []).map((r) => [r.category_name ?? r.term ?? 'Other', String(r.searches)])} />
      </Card>
    </Shell>
  );
}
''')

p.create(f"{W}/app/franchise/rules/page.tsx", r'''"use client";
import { useEffect, useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, H2, Muted, Notice, Row, Table } from '../../../components/ui';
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
      <Card>
        <H2>Rules for this franchise</H2>
        <Muted>All times are in minutes. They apply to new decisions straight away.</Muted>
        {rules.error ? <Notice kind="error">{rules.error}</Notice> : null}
        <Row>
          <Field label="Customer may reschedule up to (0 to 1440) minutes before" value={reschedule} onChange={setReschedule} inputMode="numeric" maxLength={4} />
          <Field label="Wait before reporting a no-show (5 to 240)" value={grace} onChange={setGrace} inputMode="numeric" maxLength={3} />
          <Field label="A cancel this close to the start is late (0 to 2880)" value={late} onChange={setLate} inputMode="numeric" maxLength={4} />
        </Row>
        <Row><Button label="Save rules" disabled={busy || !valid || !franchiseId} onClick={() => { void save(); }} /></Row>
      </Card>
      <Card>
        <H2>Strikes against providers</H2>
        <Muted>Strikes lower a provider's reliability score. Remove one if it was unfair.</Muted>
        {strikes.error ? <Notice kind="error">{strikes.error}</Notice> : null}
        <Table head={['Provider', 'What', 'When', '']} empty="No strikes." loading={strikes.loading}
          rows={(strikes.data ?? []).map((s) => [s.vendor_id.slice(0, 8), KIND[s.kind] ?? s.kind, new Date(s.created_at).toLocaleString(), <Button key={s.id} label="Remove strike" variant="secondary" disabled={busy} onClick={() => { void voidStrike(s.id); }} />])} />
      </Card>
    </Shell>
  );
}
''')

S = f"{W}/components/Shell.tsx"
p.replace_once(S, "  { href: '/franchise/reviews', label: 'Reviews', area: 'franchise' },\n", "  { href: '/franchise/reviews', label: 'Reviews', area: 'franchise' },\n  { href: '/franchise/moderation', label: 'Moderation', area: 'franchise' },\n  { href: '/franchise/demand', label: 'Most wanted', area: 'franchise' },\n  { href: '/franchise/rules', label: 'Order rules', area: 'franchise' },\n")

R = f"{W}/app/admin/rewards/page.tsx"
p.replace_once(R, "type Rule = { id: string; action: string; audience: 'customer' | 'vendor' | 'driver' | 'franchise'; coins: number; once_per_user: boolean; daily_cap: number | null; active: boolean };\nconst ACTIONS = [{ value: 'order_done', label: 'An order is done' }];",
"""type Rule = { id: string; action: string; audience: 'customer' | 'vendor' | 'driver' | 'franchise'; coins: number; xp: number; hold_days: number; once_per_user: boolean; daily_cap: number | null; active: boolean };
type Cost = { action: string; grants: number; coins: number; pending: number; reversed: number };
const ACTIONS = [
  { value: 'order_done', label: 'An order is done' }, { value: 'review_written', label: 'A review is written' }, { value: 'review_with_photo', label: 'A review has a photo' },
  { value: 'review_5_star', label: 'A provider gets a 5-star review' }, { value: 'vendor_no_show', label: 'A provider did not show up (customer)' }, { value: 'vendor_late_cancel', label: 'A provider cancelled late (customer)' },
  { value: 'vendor_invited_first_job', label: 'An invited provider finished a first job (inviter)' }, { value: 'invited_vendor_first_job', label: 'An invited provider finished a first job (new provider)' }, { value: 'handyman_joined', label: 'A handyman a customer invited joined' },
];""")
p.replace_once(R, "select('id, action, audience, coins, once_per_user, daily_cap, active')", "select('id, action, audience, coins, xp, hold_days, once_per_user, daily_cap, active')")
p.replace_once(R, "  const coin = types.data?.find", "  const cost = useLoad<Cost[]>(async () => (client ? client.rpc('reward_cost_report', { p_days: 30 }) : { data: null, error: { message: 'not connected' } }));\n  const coin = types.data?.find")
p.replace_once(R, "  const [cap, setCap] = useState('');\n", "  const [cap, setCap] = useState('');\n  const [xp, setXp] = useState('');\n  const [hold, setHold] = useState('');\n")
p.replace_once(R, "    const ok = await run(async () => client.from('reward_rules').insert({ action, audience, coins: n, once_per_user: once, daily_cap: dailyCap }), 'Rule added', rules.reload);\n    if (ok) { setCoins(''); setCap(''); setOnce(false); }",
 "    const ok = await run(async () => client.from('reward_rules').insert({ action, audience, coins: n, xp: xp.trim() === '' ? 0 : Number(xp), hold_days: hold.trim() === '' ? 0 : Number(hold), once_per_user: once, daily_cap: dailyCap }), 'Rule added', async () => { await rules.reload(); await cost.reload(); });\n    if (ok) { setCoins(''); setCap(''); setXp(''); setHold(''); setOnce(false); }")
p.replace_once(R, "  const capValid = cap.trim() === '' || (Number.isInteger(Number(cap)) && Number(cap) >= 1);", "  const capValid = cap.trim() === '' || (Number.isInteger(Number(cap)) && Number(cap) >= 1);\n  const xpValid = xp.trim() === '' || (Number.isInteger(Number(xp)) && Number(xp) >= 0 && Number(xp) <= 100000);\n  const holdValid = hold.trim() === '' || (Number.isInteger(Number(hold)) && Number(hold) >= 0 && Number(hold) <= 60);")
p.replace_once(R, "head={['When', 'Who', 'Coins', 'Max per day', 'Once only', 'Active', '']}", "head={['When', 'Who', 'Coins', 'XP', 'Held for (days)', 'Max per day', 'Once only', 'Active', '']}")
p.replace_once(R, "String(r.coins), r.daily_cap === null", "String(r.coins), String(r.xp), String(r.hold_days), r.daily_cap === null")
p.replace_once(R, "          <Field label=\"Max per day (optional)\" value={cap} onChange={setCap} inputMode=\"numeric\" maxLength={4} />\n", "          <Field label=\"XP (optional)\" value={xp} onChange={setXp} inputMode=\"numeric\" maxLength={6} />\n          <Field label=\"Hold for days (optional, finished orders only)\" value={hold} onChange={setHold} inputMode=\"numeric\" maxLength={2} />\n          <Field label=\"Max per day (optional)\" value={cap} onChange={setCap} inputMode=\"numeric\" maxLength={4} />\n")
p.replace_once(R, "disabled={busy || !coin || !(Number(coins) >= 1) || !capValid} /></Row>\n      </Card>", """disabled={busy || !coin || !(Number(coins) >= 1) || !capValid || !xpValid || !holdValid} /></Row>
      </Card>
      <Card>
        <H2>What rewards cost (last 30 days)</H2>
        <Muted>Coins paid out by action, rewards still on hold, and rewards taken back. Use it to judge a rule before raising it. One person can earn at most 20 rewards a day whatever the rules say.</Muted>
        {cost.error ? <Notice kind="error">{cost.error}</Notice> : null}
        <Table head={['Action', 'Times given', 'Coins paid', 'On hold', 'Taken back']} empty="Nothing paid yet." loading={cost.loading}
          rows={(cost.data ?? []).map((c) => [actionLabel(c.action), String(c.grants), String(c.coins), String(c.pending), String(c.reversed)])} />
      </Card>""")
p.apply()
