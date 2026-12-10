#!/usr/bin/env python3
"""
Patch 2026-12-10_09_phase6-website-admin-rewards-affiliates
Phase 6: migration 0007 (master/franchise admin functions, coin rewards, affiliates with approval and pending/approved/paid commissions, dashboard stats) with DB tests, and the Next.js website apps/web (sign-in, franchise dashboard with provider approval, Master admin: franchises and staff, categories, rewards, fee plans, affiliates). Run npm install afterwards.

Run: python3 ~/Desktop/lelelolo/.patch-backups/2026-12-10_09_phase6-website-admin-rewards-affiliates.py   (other location: LELELOLO_ROOT=/path python3 <file>)
Safe: every edit target must be found EXACTLY once, new files are never overwritten, files are backed up first,
nothing is written unless every check passes, and re-running after success does nothing.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("2026-12-10_09_phase6-website-admin-rewards-affiliates")

p.replace_once(".gitignore", r'''.patch-backups/_originals/
__pycache__/
''', r'''.patch-backups/_originals/
__pycache__/
next-env.d.ts
*.tsbuildinfo
''')

p.create("apps/web/package.json", r'''{
  "name": "@lelelolo/web",
  "version": "0.0.2",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "typecheck": "tsc -p tsconfig.json",
    "test": "vitest run"
  },
  "dependencies": {
    "@lelelolo/tokens": "*",
    "@lelelolo/types": "*",
    "@supabase/supabase-js": "^2.46.0",
    "next": "14.2.35",
    "react": "18.3.1",
    "react-dom": "18.3.1"
  },
  "devDependencies": {
    "@types/node": "^20.17.0",
    "@types/react": "~18.3.12",
    "@types/react-dom": "~18.3.1"
  }
}
''')

p.create("apps/web/.env.example", r'''# Supabase TEST project only. Never put the service_role key here: the website uses the public anon key and row-level security.
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=
''')

p.create("apps/web/next.config.mjs", r'''/** @type {import('next').NextConfig} */
const nextConfig = {
  // The shared packages are TypeScript source, so Next compiles them too.
  transpilePackages: ['@lelelolo/tokens', '@lelelolo/types'],
  reactStrictMode: true,
};
export default nextConfig;
''')

p.create("apps/web/tsconfig.json", r'''{
  "extends": "../../tsconfig.base.json",
  "compilerOptions": {
    "jsx": "preserve",
    "lib": ["ES2022", "DOM", "DOM.Iterable"],
    "allowJs": false,
    "incremental": true,
    "plugins": [{ "name": "next" }],
    "paths": { "@/*": ["./src/*"] }
  },
  "include": ["next-env.d.ts", "src/**/*.ts", "src/**/*.tsx", ".next/types/**/*.ts"],
  "exclude": ["node_modules"]
}
''')

p.create("apps/web/src/app/layout.tsx", r'''import type { Metadata, Viewport } from 'next';
import type { ReactNode } from 'react';
import { colors } from '@lelelolo/tokens';

export const metadata: Metadata = { title: 'Lelelolo admin', description: 'Master admin and franchise dashboard' };
export const viewport: Viewport = { width: 'device-width', initialScale: 1 };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body style={{ margin: 0, background: colors.background, color: colors.text, fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans Thai", sans-serif' }}>{children}</body>
    </html>
  );
}
''')

p.create("apps/web/src/app/page.tsx", r''''use client';
import { useRouter } from 'next/navigation';
import { useEffect } from 'react';
import { spacing } from '@lelelolo/tokens';
import { Button, Card, H1, Muted, Notice } from '../components/ui';
import { homeFor } from '../lib/access';
import { useSession } from '../lib/useSession';

/** Sends people to their own page. */
export default function Home() {
  const session = useSession();
  const router = useRouter();
  useEffect(() => {
    if (session.status === 'signed_out') router.replace('/login');
    if (session.status === 'signed_in') { const home = homeFor(session.profile?.role ?? null); if (home) router.replace(home); }
  }, [session, router]);
  if (session.status === 'unconfigured') return <main style={{ padding: spacing.xl }}><Card><H1>Not connected yet</H1><Muted>Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY in apps/web/.env.local, then restart.</Muted></Card></main>;
  if (session.status === 'signed_in' && homeFor(session.profile?.role ?? null) === null) {
    return <main style={{ padding: spacing.xl, maxWidth: 560 }}><Card><H1>No access</H1><Notice kind="error">This website is for franchise staff and the master account. Customers and providers use the apps.</Notice><Button label="Sign out" variant="secondary" onClick={() => { void session.signOut(); }} /></Card></main>;
  }
  return <main style={{ padding: spacing.xl }}><Muted>Loading…</Muted></main>;
}
''')

p.create("apps/web/src/app/admin/page.tsx", r''''use client';
import { Shell } from '../../components/Shell';
import { Stats } from '../../components/Stats';
import { VendorQueue } from '../../components/VendorQueue';

export default function AdminHome() {
  return (
    <Shell area="master" title="Overview">
      <Stats franchiseId={null} />
      <VendorQueue franchiseId={null} />
    </Shell>
  );
}
''')

p.create("apps/web/src/app/admin/affiliates/page.tsx", r''''use client';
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
        <Table head={['Date', 'Affiliate', 'Reference', 'Amount', 'Status']} empty="No commissions yet." rows={commissions.slice(0, 50).map((c) => [new Date(c.created_at).toLocaleDateString('en-GB'), nameOf(c.affiliate_id), c.source, formatBaht(c.amount_minor), c.status])} />
      </Card>
    </Shell>
  );
}
''')

p.create("apps/web/src/app/admin/categories/page.tsx", r''''use client';
import { useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, H2, Muted, Notice, Row, Switch, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Category = { id: string; group_name: string; name: string; instant_request: boolean; active: boolean };

export default function Categories() {
  const client = getClient();
  const { data, error, reload } = useLoad<Category[]>(async () => (client ? client.from('categories').select('id, group_name, name, instant_request, active').order('group_name').order('name') : { data: null, error: { message: 'not connected' } }));
  const [group, setGroup] = useState('');
  const [name, setName] = useState('');
  const { busy, message, run } = useAction();

  const add = async () => {
    if (!client) return;
    const ok = await run(async () => client.from('categories').insert({ group_name: group.trim(), name: name.trim() }), 'Category added', reload);
    if (ok) setName('');
  };
  const patch = (id: string, change: Partial<Pick<Category, 'instant_request' | 'active'>>) =>
    run(async () => (client ? client.from('categories').update(change).eq('id', id) : { error: { message: 'not connected' } }), 'Saved', reload);

  return (
    <Shell area="master" title="Categories">
      <Card>
        <H2>Service categories</H2>
        <Muted>"Request now" lets customers ask for this service and get offers within minutes. Turn it on only for urgent services such as plumbing or electrical. Hiding a category hides it from new shops and search.</Muted>
        {error ? <Notice kind="error">{error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Table
          head={['Group', 'Category', 'Request now', 'Visible']}
          empty="No categories yet."
          rows={(data ?? []).map((c) => [
            c.group_name, c.name,
            <Switch key={`i${c.id}`} label={c.instant_request ? 'On' : 'Off'} value={c.instant_request} disabled={busy} onChange={(v) => { void patch(c.id, { instant_request: v }); }} />,
            <Switch key={`a${c.id}`} label={c.active ? 'Shown' : 'Hidden'} value={c.active} disabled={busy} onChange={(v) => { void patch(c.id, { active: v }); }} />,
          ])}
        />
        <Row>
          <Field label="Group" value={group} onChange={setGroup} placeholder="Home services" maxLength={60} />
          <Field label="Category name" value={name} onChange={setName} placeholder="Plumbing" maxLength={60} />
          <Button label="Add category" onClick={() => { void add(); }} disabled={busy || group.trim() === '' || name.trim() === ''} />
        </Row>
      </Card>
    </Shell>
  );
}
''')

p.create("apps/web/src/app/admin/fees/page.tsx", r''''use client';
import { useState } from 'react';
import { bahtToMinor, formatBaht } from '@lelelolo/types';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, H2, Muted, Notice, Row, Select, Table } from '../../../components/ui';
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
  const minor = model === 'free' ? 0 : bahtToMinor(amount);
  const scopeName = (id: string | null) => (id === null ? 'Everywhere' : franchises.data?.find((f) => f.id === id)?.name ?? '—');

  const add = async () => {
    if (!client || minor === null) return;
    const ok = await run(async () => client.from('fee_plans').insert({ name: name.trim(), model, amount_minor: minor, franchise_id: scope || null }), 'Plan added', plans.reload);
    if (ok) { setName(''); setAmount(''); }
  };

  return (
    <Shell area="master" title="Fee plans">
      <Card>
        <H2>Provider plans</H2>
        <Muted>Everything is free during beta. Plans you add here are stored for later and are not charged yet.</Muted>
        {plans.error ? <Notice kind="error">{plans.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Table head={['Plan', 'Model', 'Amount', 'Where']} empty="No plans yet." rows={(plans.data ?? []).map((p) => [p.name, modelLabel(p.model), p.model === 'free' ? '—' : formatBaht(p.amount_minor), scopeName(p.franchise_id)])} />
        <Row>
          <Field label="Plan name" value={name} onChange={setName} maxLength={60} />
          <Select label="Model" value={model} onChange={setModel} options={MODELS} />
          {model !== 'free' ? <Field label="Amount in baht" value={amount} onChange={setAmount} inputMode="decimal" maxLength={10} /> : null}
          <Select label="Where" value={scope} onChange={setScope} options={[{ value: '', label: 'Everywhere' }, ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />
          <Button label="Add plan" onClick={() => { void add(); }} disabled={busy || name.trim() === '' || minor === null} />
        </Row>
      </Card>
    </Shell>
  );
}
''')

p.create("apps/web/src/app/admin/franchises/page.tsx", r''''use client';
import { useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, H2, Muted, Notice, Row, Select, Table } from '../../../components/ui';
import { toE164 } from '../../../lib/access';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Franchise = { id: string; name: string; plan: 'standard' | 'white_label'; is_master: boolean };
const PLANS = [{ value: 'standard', label: 'Standard' }, { value: 'white_label', label: 'White-label' }];
const ROLES = [{ value: 'franchise', label: 'Franchise staff' }, { value: 'affiliate', label: 'Affiliate' }, { value: 'customer', label: 'Customer' }];

export default function Franchises() {
  const client = getClient();
  const { data, error, reload } = useLoad<Franchise[]>(async () => (client ? client.from('franchises').select('id, name, plan, is_master').order('name') : { data: null, error: { message: 'not connected' } }));
  const [name, setName] = useState('');
  const [plan, setPlan] = useState('standard');
  const create = useAction();
  const [phone, setPhone] = useState('');
  const [role, setRole] = useState('franchise');
  const [franchise, setFranchise] = useState('');
  const assign = useAction();
  const real = (data ?? []).filter((f) => !f.is_master);

  const add = async () => {
    if (!client || name.trim() === '') return;
    const ok = await create.run(async () => client.from('franchises').insert({ name: name.trim(), plan }), 'Franchise added', reload);
    if (ok) setName('');
  };
  const setRoleFor = async () => {
    const e164 = toE164(phone);
    if (!client || !e164) return;
    const found = await client.from('profiles').select('id').eq('phone', e164).maybeSingle();
    if (found.error || !found.data) { await assign.run(async () => ({ error: { message: 'user not found' } }), 'Role updated'); return; }
    await assign.run(async () => client.rpc('set_user_role', { p_user: (found.data as { id: string }).id, p_role: role, p_franchise: role === 'franchise' ? (franchise || real[0]?.id || null) : null }), 'Role updated');
  };

  return (
    <Shell area="master" title="Franchises and staff">
      <Card>
        <H2>Franchises</H2>
        {error ? <Notice kind="error">{error}</Notice> : null}
        <Table head={['Name', 'Plan']} empty="No franchises yet." rows={real.map((f) => [f.name, f.plan === 'white_label' ? 'White-label' : 'Standard'])} />
        <Row>
          <Field label="New franchise name" value={name} onChange={setName} maxLength={80} />
          <Select label="Plan" value={plan} onChange={setPlan} options={PLANS} />
          <Button label="Add franchise" onClick={() => { void add(); }} disabled={create.busy || name.trim() === ''} />
        </Row>
        {create.message ? <Notice kind={create.message.kind}>{create.message.text}</Notice> : null}
      </Card>
      <Card>
        <H2>Give someone a role</H2>
        <Muted>The person must have signed in once (in an app or on this website) so their account exists.</Muted>
        <Row>
          <Field label="Their phone number" value={phone} onChange={setPhone} type="tel" inputMode="tel" placeholder="081 234 5678" />
          <Select label="Role" value={role} onChange={setRole} options={ROLES} />
          {role === 'franchise' ? <Select label="Franchise" value={franchise || real[0]?.id || ''} onChange={setFranchise} options={real.map((f) => ({ value: f.id, label: f.name }))} /> : null}
          <Button label="Save role" onClick={() => { void setRoleFor(); }} disabled={assign.busy || toE164(phone) === null} />
        </Row>
        {assign.message ? <Notice kind={assign.message.kind}>{assign.message.text}</Notice> : null}
      </Card>
    </Shell>
  );
}
''')

p.create("apps/web/src/app/admin/rewards/page.tsx", r''''use client';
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
''')

p.create("apps/web/src/app/franchise/page.tsx", r''''use client';
import { useState } from 'react';
import { Stats } from '../../components/Stats';
import { Shell } from '../../components/Shell';
import { Card, Muted, Select } from '../../components/ui';
import { VendorQueue } from '../../components/VendorQueue';
import { getClient } from '../../lib/supabase';
import { useLoad } from '../../lib/useLoad';
import { useSession } from '../../lib/useSession';

type Franchise = { id: string; name: string };

/** Lean franchise dashboard: numbers and provider approval. Staff see their own franchise; the master can pick one. */
export default function FranchisePage() {
  const session = useSession();
  const client = getClient();
  const role = session.status === 'signed_in' ? session.profile?.role : null;
  const own = session.status === 'signed_in' ? session.profile?.franchise_id ?? null : null;
  const list = useLoad<Franchise[]>(async () => (client ? client.from('franchises').select('id, name').order('name') : { data: null, error: { message: 'not connected' } }), role === 'master');
  const [picked, setPicked] = useState<string>('');
  const franchiseId = role === 'master' ? (picked || list.data?.find((f) => !!f.id)?.id || null) : own;

  return (
    <Shell area="franchise" title="My franchise">
      {role === 'master' ? <Select label="Franchise" value={franchiseId ?? ''} onChange={setPicked} options={(list.data ?? []).map((f) => ({ value: f.id, label: f.name }))} /> : null}
      {franchiseId ? (
        <>
          <Stats key={franchiseId} franchiseId={franchiseId} />
          <VendorQueue key={`q-${franchiseId}`} franchiseId={franchiseId} />
        </>
      ) : <Card><Muted>No franchise is linked to this account yet.</Muted></Card>}
    </Shell>
  );
}
''')

p.create("apps/web/src/app/login/page.tsx", r''''use client';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { spacing } from '@lelelolo/tokens';
import { friendlyOrderError } from '@lelelolo/types';
import { Button, Card, Field, H1, Muted, Notice, Stack } from '../../components/ui';
import { toE164 } from '../../lib/access';
import { getClient } from '../../lib/supabase';

/** Phone number and a code by SMS, the same sign-in as the apps. */
export default function Login() {
  const router = useRouter();
  const [phone, setPhone] = useState('');
  const [code, setCode] = useState('');
  const [sent, setSent] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const client = getClient();

  const send = async () => {
    const e164 = toE164(phone);
    if (!client) { setError('The website is not connected yet. See apps/web/.env.example'); return; }
    if (!e164) { setError('Enter your phone number, for example 081 234 5678'); return; }
    setBusy(true); setError(null);
    const { error: e } = await client.auth.signInWithOtp({ phone: e164 });
    setBusy(false);
    if (e) setError(friendlyOrderError(e.message)); else setSent(e164);
  };
  const verify = async () => {
    if (!client || !sent) return;
    setBusy(true); setError(null);
    const { error: e } = await client.auth.verifyOtp({ phone: sent, token: code.trim(), type: 'sms' });
    setBusy(false);
    if (e) setError('That code did not work. Check it and try again'); else router.replace('/');
  };

  return (
    <main style={{ padding: spacing.xl, maxWidth: 420, margin: '0 auto' }}>
      <Card>
        <H1>Sign in</H1>
        <Muted>Lelelolo admin · Beta</Muted>
        {sent === null ? (
          <Stack>
            <Field label="Phone number" value={phone} onChange={setPhone} type="tel" inputMode="tel" placeholder="081 234 5678" />
            <Button label={busy ? 'Sending…' : 'Send code'} onClick={() => { void send(); }} disabled={busy} />
          </Stack>
        ) : (
          <Stack>
            <Muted>We sent a code to {sent}.</Muted>
            <Field label="Code" value={code} onChange={setCode} inputMode="numeric" maxLength={8} />
            <Button label={busy ? 'Checking…' : 'Sign in'} onClick={() => { void verify(); }} disabled={busy || code.trim().length < 4} />
            <Button label="Use another number" variant="secondary" onClick={() => { setSent(null); setCode(''); }} />
          </Stack>
        )}
        {error ? <Notice kind="error">{error}</Notice> : null}
      </Card>
    </main>
  );
}
''')

p.create("apps/web/src/components/Shell.tsx", r''''use client';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, type ReactNode } from 'react';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { canOpen, homeFor, type Area } from '../lib/access';
import { useSession } from '../lib/useSession';
import { Button, Card, H1, Muted, Notice, Stack } from './ui';

const NAV: readonly { href: string; label: string; area: Area }[] = [
  { href: '/admin', label: 'Overview', area: 'master' },
  { href: '/admin/franchises', label: 'Franchises and staff', area: 'master' },
  { href: '/admin/categories', label: 'Categories', area: 'master' },
  { href: '/admin/rewards', label: 'Rewards', area: 'master' },
  { href: '/admin/fees', label: 'Fee plans', area: 'master' },
  { href: '/admin/affiliates', label: 'Affiliates', area: 'master' },
  { href: '/franchise', label: 'My franchise', area: 'franchise' },
];

/** Page frame with navigation. Sends signed-out people to sign-in and shows a plain message to anyone without access. */
export const Shell = ({ area, title, children }: { area: Area; title: string; children: ReactNode }) => {
  const session = useSession();
  const router = useRouter();
  useEffect(() => { if (session.status === 'signed_out') router.replace('/login'); }, [session.status, router]);

  if (session.status === 'loading' || session.status === 'signed_out') return <main style={{ padding: spacing.xl }}><Muted>Loading…</Muted></main>;
  if (session.status === 'unconfigured') return <main style={{ padding: spacing.xl, maxWidth: 560 }}><Card><H1>Not connected yet</H1><Muted>Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY in apps/web/.env.local (see apps/web/.env.example), then restart the website.</Muted></Card></main>;

  const role = session.profile?.role ?? null;
  if (!canOpen(role, area)) {
    const home = homeFor(role);
    return (
      <main style={{ padding: spacing.xl, maxWidth: 560 }}>
        <Card>
          <H1>No access</H1>
          <Notice kind="error">{role === null ? 'Your account has no profile yet.' : 'This account does not have access to this page.'}</Notice>
          <Stack gap={spacing.sm}>
            {home ? <Link href={home}>Go to your page</Link> : <Muted>The website is for franchise staff and the master account. Customers and providers use the apps.</Muted>}
            <Button label="Sign out" variant="secondary" onClick={() => { void session.signOut(); }} />
          </Stack>
        </Card>
      </main>
    );
  }

  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', minHeight: '100vh' }}>
      <nav aria-label="Main" style={{ width: 220, flexShrink: 0, padding: spacing.lg, borderRight: `${sizes.borderThin}px solid ${colors.border}`, background: colors.surface, display: 'flex', flexDirection: 'column', gap: spacing.xs }}>
        <strong style={{ fontSize: fontSizes.title, color: colors.primary }}>Lelelolo</strong>
        <span style={{ fontSize: fontSizes.caption, color: colors.textMuted, marginBottom: spacing.md }}>Beta · {role === 'master' ? 'Master admin' : 'Franchise'}</span>
        {NAV.filter((n) => canOpen(role, n.area)).map((n) => (
          <Link key={n.href} href={n.href} style={{ padding: `${spacing.sm}px ${spacing.md}px`, borderRadius: radius.md, color: colors.text, textDecoration: 'none', fontSize: fontSizes.body }}>{n.label}</Link>
        ))}
        <div style={{ marginTop: spacing.lg }}><Button label="Sign out" variant="secondary" onClick={() => { void session.signOut(); }} /></div>
      </nav>
      <main style={{ flex: 1, minWidth: 280, padding: spacing.xl, display: 'flex', flexDirection: 'column', gap: spacing.lg }}>
        <H1>{title}</H1>
        {children}
      </main>
    </div>
  );
};
''')

p.create("apps/web/src/components/Stats.tsx", r''''use client';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { formatBaht } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
import { useLoad } from '../lib/useLoad';
import { Card, Notice, Row } from './ui';

type StatsRow = { vendors_total: number; vendors_pending: number; vendors_approved: number; vendors_online: number; customers: number; orders_30d: number; orders_done_30d: number; gross_done_30d_minor: number };

const Tile = ({ label, value }: { label: string; value: string }) => (
  <div style={{ minWidth: 140, display: 'flex', flexDirection: 'column', gap: spacing.xs }}>
    <span style={{ fontSize: fontSizes.headline, fontWeight: 700, color: colors.text }}>{value}</span>
    <span style={{ fontSize: fontSizes.caption, color: colors.textMuted }}>{label}</span>
  </div>
);

/** Numbers for one franchise, or for every franchise when `franchiseId` is null (master only). The database refuses anyone else. */
export const Stats = ({ franchiseId }: { franchiseId: string | null }) => {
  const client = getClient();
  const { data, error } = useLoad<StatsRow[]>(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    return client.rpc('franchise_stats', { p_franchise: franchiseId });
  });
  const s = data?.[0];
  return (
    <Card>
      {error ? <Notice kind="error">{error}</Notice> : null}
      {s ? (
        <Row gap={spacing.xl}>
          <Tile label="Providers" value={String(s.vendors_total)} />
          <Tile label="Waiting for approval" value={String(s.vendors_pending)} />
          <Tile label="Approved" value={String(s.vendors_approved)} />
          <Tile label="Online now" value={String(s.vendors_online)} />
          <Tile label="Customers" value={String(s.customers)} />
          <Tile label="Orders, last 30 days" value={String(s.orders_30d)} />
          <Tile label="Done, last 30 days" value={String(s.orders_done_30d)} />
          <Tile label="Value done, last 30 days" value={formatBaht(Number(s.gross_done_30d_minor))} />
        </Row>
      ) : error ? null : <Notice kind="info">Loading…</Notice>}
    </Card>
  );
};
''')

p.create("apps/web/src/components/VendorQueue.tsx", r''''use client';
import { useState } from 'react';
import { spacing } from '@lelelolo/tokens';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { Button, Card, H2, Notice, Row, Select, Table } from './ui';

type VendorRow = { id: string; franchise_id: string; shop_name: string; approval_status: 'draft' | 'pending' | 'approved' | 'rejected'; online: boolean; category_id: string | null; created_at: string };
type Category = { id: string; name: string };

const FILTERS = [
  { value: 'pending', label: 'Waiting for approval' }, { value: 'approved', label: 'Approved' },
  { value: 'rejected', label: 'Rejected' }, { value: 'draft', label: 'Not sent yet' },
] as const;

/** Providers of one franchise (or all, for the master). Approve or reject; the database checks that you may. */
export const VendorQueue = ({ franchiseId }: { franchiseId: string | null }) => {
  const client = getClient();
  const [filter, setFilter] = useState<VendorRow['approval_status']>('pending');
  const { data, error, reload } = useLoad<VendorRow[]>(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    let q = client.from('vendors').select('id, franchise_id, shop_name, approval_status, online, category_id, created_at').order('created_at', { ascending: false }).limit(200);
    if (franchiseId) q = q.eq('franchise_id', franchiseId);
    return q;
  });
  const cats = useLoad<Category[]>(async () => (client ? client.from('categories').select('id, name') : { data: null, error: { message: 'not connected' } }));
  const { busy, message, run } = useAction();
  const nameOf = (id: string | null) => cats.data?.find((c) => c.id === id)?.name ?? '—';
  const rows = (data ?? []).filter((v) => v.approval_status === filter);

  const decide = (id: string, to: 'approved' | 'rejected') =>
    run(async () => (client ? client.from('vendors').update({ approval_status: to }).eq('id', id) : { error: { message: 'not connected' } }), to === 'approved' ? 'Approved' : 'Rejected', reload);

  return (
    <Card>
      <H2>Providers</H2>
      <Row><Select label="Show" value={filter} onChange={(v) => setFilter(v as VendorRow['approval_status'])} options={FILTERS} /></Row>
      {error ? <Notice kind="error">{error}</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <Table
        head={['Shop', 'Category', 'Online', 'Sent', '']}
        empty="No providers here."
        rows={rows.map((v) => [
          v.shop_name || '(no name)', nameOf(v.category_id), v.online ? 'Yes' : 'No', new Date(v.created_at).toLocaleDateString('en-GB'),
          <div key={v.id} style={{ display: 'flex', gap: spacing.sm }}>
            {v.approval_status !== 'approved' ? <Button label="Approve" disabled={busy || v.approval_status === 'draft'} onClick={() => { void decide(v.id, 'approved'); }} /> : null}
            {v.approval_status !== 'rejected' ? <Button label="Reject" variant="secondary" disabled={busy || v.approval_status === 'draft'} onClick={() => { void decide(v.id, 'rejected'); }} /> : null}
          </div>,
        ])}
      />
    </Card>
  );
};
''')

p.create("apps/web/src/components/ui.tsx", r''''use client';
import type { CSSProperties, ReactNode } from 'react';
import { colors, fontSizes, minHitArea, radius, sizes, spacing } from '@lelelolo/tokens';

const base: CSSProperties = { fontSize: fontSizes.body, color: colors.text };

export const H1 = ({ children }: { children: ReactNode }) => <h1 style={{ fontSize: fontSizes.headline, fontWeight: 700, margin: 0, color: colors.text }}>{children}</h1>;
export const H2 = ({ children }: { children: ReactNode }) => <h2 style={{ fontSize: fontSizes.title, fontWeight: 700, margin: 0, color: colors.text }}>{children}</h2>;
export const Muted = ({ children }: { children: ReactNode }) => <p style={{ ...base, color: colors.textMuted, margin: 0 }}>{children}</p>;
export const Stack = ({ children, gap = spacing.md }: { children: ReactNode; gap?: number }) => <div style={{ display: 'flex', flexDirection: 'column', gap }}>{children}</div>;
export const Row = ({ children, gap = spacing.sm }: { children: ReactNode; gap?: number }) => <div style={{ display: 'flex', flexWrap: 'wrap', gap, alignItems: 'center' }}>{children}</div>;

export const Card = ({ children }: { children: ReactNode }) => (
  <section style={{ background: colors.surface, border: `${sizes.borderThin}px solid ${colors.border}`, borderRadius: radius.lg, padding: spacing.lg, display: 'flex', flexDirection: 'column', gap: spacing.md }}>{children}</section>
);

export const Notice = ({ kind, children }: { kind: 'error' | 'ok' | 'info'; children: ReactNode }) => (
  <p role={kind === 'error' ? 'alert' : 'status'} style={{ ...base, margin: 0, color: kind === 'error' ? colors.danger : kind === 'ok' ? colors.success : colors.textMuted }}>{children}</p>
);

export const Button = ({ label, onClick, variant = 'primary', disabled = false, type = 'button' }: { label: string; onClick?: () => void; variant?: 'primary' | 'secondary'; disabled?: boolean; type?: 'button' | 'submit' }) => (
  <button
    type={type}
    onClick={onClick}
    disabled={disabled}
    style={{
      minHeight: minHitArea, padding: `0 ${spacing.lg}px`, borderRadius: radius.md, fontSize: fontSizes.body, fontWeight: 500, cursor: disabled ? 'not-allowed' : 'pointer', opacity: disabled ? 0.5 : 1,
      background: variant === 'primary' ? colors.primary : colors.background, color: variant === 'primary' ? colors.primaryText : colors.text,
      border: variant === 'primary' ? 'none' : `${sizes.borderThin}px solid ${colors.border}`,
    }}
  >{label}</button>
);

const inputStyle: CSSProperties = { minHeight: minHitArea, padding: `0 ${spacing.md}px`, borderRadius: radius.md, border: `${sizes.borderThin}px solid ${colors.border}`, fontSize: fontSizes.body, color: colors.text, background: colors.background, boxSizing: 'border-box', width: '100%' };

export const Field = ({ label, value, onChange, placeholder, type = 'text', inputMode, maxLength }: { label: string; value: string; onChange: (v: string) => void; placeholder?: string; type?: string; inputMode?: 'text' | 'numeric' | 'decimal' | 'tel'; maxLength?: number }) => (
  <label style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs, flex: 1, minWidth: 160 }}>
    <span style={{ ...base, fontWeight: 500 }}>{label}</span>
    <input style={inputStyle} value={value} type={type} inputMode={inputMode} maxLength={maxLength} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} />
  </label>
);

export const Select = ({ label, value, onChange, options }: { label: string; value: string; onChange: (v: string) => void; options: readonly { value: string; label: string }[] }) => (
  <label style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs, flex: 1, minWidth: 160 }}>
    <span style={{ ...base, fontWeight: 500 }}>{label}</span>
    <select style={inputStyle} value={value} onChange={(e) => onChange(e.target.value)}>
      {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
    </select>
  </label>
);

/** The slide switch used everywhere instead of check boxes (project rule). Works with mouse, touch and keyboard. */
export const Switch = ({ label, value, onChange, disabled = false }: { label: string; value: boolean; onChange: (next: boolean) => void; disabled?: boolean }) => (
  <button
    type="button" role="switch" aria-checked={value} aria-label={label} disabled={disabled} onClick={() => onChange(!value)}
    style={{ display: 'inline-flex', alignItems: 'center', gap: spacing.sm, minHeight: minHitArea, background: 'none', border: 'none', padding: 0, cursor: disabled ? 'not-allowed' : 'pointer', opacity: disabled ? 0.5 : 1, ...base }}
  >
    <span style={{ position: 'relative', width: sizes.toggleTrackWidth, height: sizes.toggleTrackHeight, borderRadius: radius.pill, background: value ? colors.primary : colors.toggleOff, transition: 'background 120ms' }}>
      <span style={{ position: 'absolute', top: (sizes.toggleTrackHeight - sizes.toggleKnob) / 2, left: value ? sizes.toggleTrackWidth - sizes.toggleKnob - (sizes.toggleTrackHeight - sizes.toggleKnob) / 2 : (sizes.toggleTrackHeight - sizes.toggleKnob) / 2, width: sizes.toggleKnob, height: sizes.toggleKnob, borderRadius: radius.pill, background: colors.toggleKnob, transition: 'left 120ms' }} />
    </span>
    <span>{label}</span>
  </button>
);

export const Table = ({ head, rows, empty }: { head: readonly string[]; rows: readonly (readonly ReactNode[])[]; empty: string }) => (
  <div style={{ overflowX: 'auto' }}>
    <table style={{ borderCollapse: 'collapse', width: '100%', ...base }}>
      <thead><tr>{head.map((h) => <th key={h} style={{ textAlign: 'left', padding: spacing.sm, borderBottom: `${sizes.borderThin}px solid ${colors.border}`, color: colors.textMuted, fontWeight: 500, fontSize: fontSizes.caption }}>{h}</th>)}</tr></thead>
      <tbody>
        {rows.length === 0 ? <tr><td colSpan={head.length} style={{ padding: spacing.md, color: colors.textMuted }}>{empty}</td></tr> : null}
        {rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j} style={{ padding: spacing.sm, borderBottom: `${sizes.borderThin}px solid ${colors.border}`, verticalAlign: 'middle' }}>{c}</td>)}</tr>)}
      </tbody>
    </table>
  </div>
);
''')

p.create("apps/web/src/lib/access.test.ts", r'''import { describe, expect, it } from 'vitest';
import { bpsToPercent, canOpen, homeFor, percentToBps, toE164 } from './access';

describe('access', () => {
  it('master opens everything, franchise staff only the franchise area, nobody else anything', () => {
    expect(canOpen('master', 'master')).toBe(true);
    expect(canOpen('master', 'franchise')).toBe(true);
    expect(canOpen('franchise', 'franchise')).toBe(true);
    expect(canOpen('franchise', 'master')).toBe(false);
    for (const r of ['vendor', 'customer', 'driver', 'affiliate', null] as const) { expect(canOpen(r, 'master')).toBe(false); expect(canOpen(r, 'franchise')).toBe(false); }
  });
  it('sends people to the right home', () => {
    expect(homeFor('master')).toBe('/admin');
    expect(homeFor('franchise')).toBe('/franchise');
    expect(homeFor('customer')).toBeNull();
    expect(homeFor(null)).toBeNull();
  });
  it('reads Thai phone numbers', () => {
    expect(toE164('081 234 5678')).toBe('+66812345678');
    expect(toE164('+66812345678')).toBe('+66812345678');
    expect(toE164('(081) 234-5678')).toBe('+66812345678');
    expect(toE164('12')).toBeNull();
    expect(toE164('abc')).toBeNull();
  });
  it('converts commission percentages', () => {
    expect(percentToBps('7.5')).toBe(750);
    expect(percentToBps('7,5')).toBe(750);
    expect(percentToBps('20')).toBe(2000);
    expect(percentToBps('20.1')).toBeNull();
    expect(percentToBps('-1')).toBeNull();
    expect(percentToBps('')).toBeNull();
    expect(percentToBps('abc')).toBeNull();
    expect(bpsToPercent(1000)).toBe('10%');
    expect(bpsToPercent(750)).toBe('7.50%');
  });
});
''')

p.create("apps/web/src/lib/access.ts", r'''export type Role = 'master' | 'franchise' | 'vendor' | 'customer' | 'driver' | 'affiliate';
export type Area = 'master' | 'franchise';

/** Who may open which part of the website. The database enforces the same rules; this only picks pages and hides links. */
export const canOpen = (role: Role | null, area: Area): boolean => (area === 'master' ? role === 'master' : role === 'master' || role === 'franchise');

/** Where a person lands after signing in, or null when this website has nothing for them. */
export const homeFor = (role: Role | null): string | null => {
  if (role === 'master') return '/admin';
  if (role === 'franchise') return '/franchise';
  return null;
};

/** "081 234 5678" or "+66812345678" becomes E.164 (+66812345678) for Thailand. Null when it cannot be read. */
export const toE164 = (input: string, dialCode = '66'): string | null => {
  const raw = input.replace(/[\s()-]/g, '');
  if (/^\+\d{8,15}$/.test(raw)) return raw;
  if (/^0\d{8,10}$/.test(raw)) return `+${dialCode}${raw.slice(1)}`;
  return null;
};

export const bpsToPercent = (bps: number): string => `${(bps / 100).toFixed(bps % 100 === 0 ? 0 : 2)}%`;
/** "7.5" or "7,5" percent to basis points; null when not a number from 0 to 20. */
export const percentToBps = (input: string): number | null => {
  const n = Number(input.trim().replace(',', '.'));
  if (!Number.isFinite(n) || input.trim() === '' || n < 0 || n > 20) return null;
  return Math.round(n * 100);
};
''')

p.create("apps/web/src/lib/supabase.ts", r'''import { createClient, type SupabaseClient } from '@supabase/supabase-js';

let client: SupabaseClient | null = null;

/** The browser client. Null when the two public settings are missing (the pages then say how to set them). */
export const getClient = (): SupabaseClient | null => {
  if (client) return client;
  // Next inlines NEXT_PUBLIC_* only when written out in full like this.
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!url || !key) return null;
  client = createClient(url, key, { auth: { persistSession: true, autoRefreshToken: true } });
  return client;
};
''')

p.create("apps/web/src/lib/useLoad.ts", r''''use client';
import { useCallback, useEffect, useState } from 'react';
import { friendlyOrderError } from '@lelelolo/types';

/** Runs a query when the page opens and again on demand. Errors are shown in plain words. */
export const useLoad = <T,>(run: () => PromiseLike<{ data: T | null; error: { message: string } | null }>, enabled = true) => {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const reload = useCallback(async () => {
    const r = await run();
    if (r.error) setError(friendlyOrderError(r.error.message)); else { setError(null); setData(r.data); }
    setLoading(false);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => { if (enabled) void reload(); }, [enabled, reload]);
  return { data, error, loading, reload };
};

/** Runs one action (a button press) and reports the outcome. */
export const useAction = () => {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ kind: 'ok' | 'error'; text: string } | null>(null);
  const run = useCallback(async (action: () => PromiseLike<{ error: { message: string } | null }>, okText: string, after?: () => Promise<void>): Promise<boolean> => {
    setBusy(true); setMessage(null);
    const r = await action();
    setBusy(false);
    if (r.error) { setMessage({ kind: 'error', text: friendlyOrderError(r.error.message) }); return false; }
    setMessage({ kind: 'ok', text: okText });
    if (after) await after();
    return true;
  }, []);
  return { busy, message, run };
};
''')

p.create("apps/web/src/lib/useSession.ts", r''''use client';
import { useCallback, useEffect, useState } from 'react';
import { getClient } from './supabase';
import type { Role } from './access';

export type Profile = { id: string; role: Role; franchise_id: string | null; display_name: string | null };
export type SessionState =
  | { status: 'loading' }
  | { status: 'unconfigured' }
  | { status: 'signed_out' }
  | { status: 'signed_in'; profile: Profile | null };

/** Who is signed in and what their profile says. The profile comes from the database, never from the page. */
export const useSession = (): SessionState & { signOut: () => Promise<void> } => {
  const [state, setState] = useState<SessionState>({ status: 'loading' });
  useEffect(() => {
    const client = getClient();
    if (!client) { setState({ status: 'unconfigured' }); return undefined; }
    let alive = true;
    const load = async (userId: string | null) => {
      if (!userId) { if (alive) setState({ status: 'signed_out' }); return; }
      const { data } = await client.from('profiles').select('id, role, franchise_id, display_name').eq('id', userId).maybeSingle();
      if (alive) setState({ status: 'signed_in', profile: (data as Profile | null) ?? null });
    };
    void client.auth.getSession().then(({ data }) => load(data.session?.user.id ?? null));
    const { data: sub } = client.auth.onAuthStateChange((_event, session) => { void load(session?.user.id ?? null); });
    return () => { alive = false; sub.subscription.unsubscribe(); };
  }, []);
  const signOut = useCallback(async () => { await getClient()?.auth.signOut(); }, []);
  return { ...state, signOut };
};
''')

p.replace_once("packages/db-tests/src/harness.ts", r'''  await db.exec(migration('0005_vendor_shop_sync.sql'));
  await db.exec(migration('0006_requests_tracking_photos.sql'));
  await db.exec(`
    insert into franchises (id, name, is_master) values ('${ID.fA}','Franchise A',false),('${ID.fB}','Franchise B',false);
''', r'''  await db.exec(migration('0005_vendor_shop_sync.sql'));
  await db.exec(migration('0006_requests_tracking_photos.sql'));
  await db.exec(migration('0007_rewards_affiliates_admin.sql'));
  await db.exec(`
    insert into franchises (id, name, is_master) values ('${ID.fA}','Franchise A',false),('${ID.fB}','Franchise B',false);
''')

p.create("packages/db-tests/src/phase6.test.ts", r'''import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };

describe('master admin functions', () => {
  it('only the master can change roles, and only for customers, staff and affiliates', async () => {
    expect(await errorOf(db, ID.staffA, `select public.set_user_role('${ID.custA}', 'franchise', '${ID.fA}')`)).toContain('only the master');
    expect(await errorOf(db, ID.custA, `select public.set_user_role('${ID.custA}', 'franchise', '${ID.fA}')`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.set_user_role('${ID.custA}', 'master', null)`)).toContain('cannot be set here');
    expect(await errorOf(db, ID.master, `select public.set_user_role('${ID.vendorA}', 'customer', null)`)).toContain('cannot be changed');
    expect(await errorOf(db, ID.master, `select public.set_user_role('${ID.custA}', 'franchise', null)`)).toContain('franchise not found');
    await as(db, ID.master, `select public.set_user_role('${ID.custA}', 'franchise', '${ID.fB}')`);
    expect(await as(db, ID.master, `select role, franchise_id from profiles where id = '${ID.custA}'`)).toEqual([{ role: 'franchise', franchise_id: ID.fB }]);
  });
  it('master manages franchises; staff and customers cannot', async () => {
    await as(db, ID.master, `insert into franchises (name) values ('Chiang Mai')`);
    expect(await errorOf(db, ID.staffA, `insert into franchises (name) values ('Nope')`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `update franchises set name = 'x'`)).toBeNull(); // RLS hides the rows: nothing changes
    expect((await as<{ name: string }>(db, ID.master, 'select name from franchises order by name')).map((r) => r.name)).not.toContain('x');
  });
  it('franchise staff approve their own providers only; rejected shops stay hidden', async () => {
    await su(`alter table vendors disable trigger vendors_rules`);
    await su(`update vendors set approval_status = 'pending', approved = false where id in ('${ID.vendorA}','${ID.vendorB}')`);
    await su(`alter table vendors enable trigger vendors_rules`);
    await as(db, ID.staffA, `update vendors set approval_status = 'approved' where id = '${ID.vendorA}'`);
    await as(db, ID.staffA, `update vendors set approval_status = 'approved' where id = '${ID.vendorB}'`);
    const rows = await as<{ id: string; approved: boolean; approval_status: string }>(db, ID.master, 'select id, approved, approval_status from vendors where id in (\'' + ID.vendorA + '\',\'' + ID.vendorB + '\')');
    expect(rows.find((r) => r.id === ID.vendorA)).toMatchObject({ approved: true, approval_status: 'approved' });
    expect(rows.find((r) => r.id === ID.vendorB)).toMatchObject({ approved: false, approval_status: 'pending' });
    await as(db, ID.staffA, `update vendors set approval_status = 'rejected' where id = '${ID.vendorA}'`);
    expect(await as(db, 'anon', `select 1 from vendors where id = '${ID.vendorA}'`)).toHaveLength(0);
  });
  it('dashboard numbers: master sees all or one franchise, staff only their own', async () => {
    const all = await as<Record<string, string | number>>(db, ID.master, 'select * from public.franchise_stats(null)');
    expect(Number(all[0]?.vendors_total)).toBe(3);
    const a = await as<Record<string, string | number>>(db, ID.staffA, `select * from public.franchise_stats('${ID.fA}')`);
    expect(a[0]).toMatchObject({ vendors_total: 2, vendors_approved: 2, vendors_online: 1, customers: 2, orders_30d: 1, orders_done_30d: 0 });
    expect(await errorOf(db, ID.staffA, `select * from public.franchise_stats('${ID.fB}')`)).toContain('not allowed');
    expect(await errorOf(db, ID.staffA, 'select * from public.franchise_stats(null)')).toContain('not allowed');
    expect(await errorOf(db, ID.custA, `select * from public.franchise_stats('${ID.fA}')`)).toContain('not allowed');
  });
});

describe('rewards', () => {
  const setup = async (onceForCustomer = false) => {
    await su(`insert into reward_rules (action, audience, coins, once_per_user) values ('order_done', 'customer', 10, ${onceForCustomer}), ('order_done', 'vendor', 20, false)`);
  };
  const balance = async (who: string) => Number((await as<{ s: string }>(db, who, `select coalesce(sum(amount),0) as s from token_ledger where user_id = '${who}' and reason like 'reward:%'`))[0]?.s);
  const done = async (id: string) => { await su(`update orders set status = 'accepted' where id = '${id}'`); await su(`update orders set status = 'started' where id = '${id}'`); await su(`alter table orders disable trigger orders_proof_guard`); await su(`update orders set proof_photo_count = 1 where id = '${id}'`); await su(`alter table orders enable trigger orders_proof_guard`); await su(`update orders set status = 'done' where id = '${id}'`); };

  it('gives coins to the customer and the provider when an order is done, using the master rules', async () => {
    await setup();
    await done(ID.orderA);
    expect(await balance(ID.custA)).toBe(10);
    expect(await balance(ID.vendorA)).toBe(20);
  });
  it('gives nothing when the rule is inactive or the coin type is missing', async () => {
    await su(`update token_types set earnable = false`);
    await setup();
    await done(ID.orderA);
    expect(await balance(ID.custA)).toBe(0);
  });
  it('honours once-per-user', async () => {
    await setup(true);
    await done(ID.orderA);
    await su(`insert into orders (id, franchise_id, customer_id, vendor_id, locked_price_minor) values ('00000000-0000-0000-0000-0000000000e9','${ID.fA}','${ID.custA}','${ID.vendorA}',1000)`);
    await done('00000000-0000-0000-0000-0000000000e9');
    expect(await balance(ID.custA)).toBe(10); // second order: no more coins
  });
  it('honours the daily cap (awards per day)', async () => {
    await su(`insert into reward_rules (action, audience, coins, daily_cap) values ('order_done', 'customer', 10, 1)`);
    await done(ID.orderA);
    await su(`insert into orders (id, franchise_id, customer_id, vendor_id, locked_price_minor) values ('00000000-0000-0000-0000-0000000000e9','${ID.fA}','${ID.custA}','${ID.vendorA}',1000)`);
    await done('00000000-0000-0000-0000-0000000000e9');
    expect(await balance(ID.custA)).toBe(10);
  });
  it('people cannot write to the ledger or the rules themselves', async () => {
    expect(await errorOf(db, ID.custA, `insert into token_ledger (user_id, token_type_id, amount, fiat_value_minor, reason) values ('${ID.custA}','${ID.tokenType}',999,0,'x')`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `insert into reward_rules (action, audience, coins) values ('x','customer',5)`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `insert into reward_rules (action, audience, coins) values ('order_done','customer',5), ('order_done','customer',6)`)).not.toBeNull(); // one active rule per action and audience
  });
});

describe('affiliates, referrals and commissions', () => {
  const apply = async (who: string) => (await as<{ c: string }>(db, who, 'select public.apply_affiliate() as c'))[0]?.c ?? '';
  const approve = async (who: string, bps = 1000) => as(db, ID.master, `select public.approve_affiliate('${who}', ${bps})`);
  // Provider A2 is the new provider who signs up with custA's code (A2 is not approved yet in these tests).
  const unapprove = () => su(`alter table vendors disable trigger vendors_rules; update vendors set approved = false, approval_status = 'pending' where id = '${ID.vendorA2}'; alter table vendors enable trigger vendors_rules`);

  it('anyone in a franchise can apply; the code is stable; the master cannot', async () => {
    const c = await apply(ID.custA);
    expect(c).toMatch(/^[A-Z0-9]{8}$/);
    expect(await apply(ID.custA)).toBe(c);
    expect(await errorOf(db, ID.master, 'select public.apply_affiliate()')).toContain('franchise');
    expect(await errorOf(db, 'anon', 'select public.apply_affiliate()')).not.toBeNull();
    expect(await errorOf(db, ID.custA2, `select public.approve_affiliate('${ID.custA}', 500)`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.approve_affiliate('${ID.custA}', 5000)`)).toContain('between');
  });
  it('a code works only after approval, only for a not-yet-approved provider, once, in the same franchise', async () => {
    await unapprove();
    const c = await apply(ID.custA);
    expect(await errorOf(db, ID.vendorA2, `select public.use_referral_code('${c}')`)).toContain('code not found'); // not approved yet
    await approve(ID.custA);
    expect(await errorOf(db, ID.vendorB, `select public.use_referral_code('${c}')`)).toContain('code not found'); // other franchise
    expect(await errorOf(db, ID.custA2, `select public.use_referral_code('${c}')`)).toContain('only providers');
    expect(await errorOf(db, ID.vendorA, `select public.use_referral_code('${c}')`)).toContain('before your shop is approved');
    await as(db, ID.vendorA2, `select public.use_referral_code('${c.toLowerCase()}')`);
    expect(await errorOf(db, ID.vendorA2, `select public.use_referral_code('${c}')`)).toContain('already used');
    expect(await as(db, ID.custA, 'select 1 from referrals')).toHaveLength(1);
    expect(await as(db, ID.vendorA2, 'select 1 from referrals')).toHaveLength(0); // the referred provider does not see the list
  });
  it('an affiliate cannot refer themselves', async () => {
    await unapprove();
    const c = await apply(ID.vendorA2);
    await approve(ID.vendorA2);
    expect(await errorOf(db, ID.vendorA2, `select public.use_referral_code('${c}')`)).toContain('own code');
  });
  it('commission = payment x rate, once per payment, pending then approved then paid, master only', async () => {
    await unapprove();
    const c = await apply(ID.custA);
    await approve(ID.custA, 1000);
    await as(db, ID.vendorA2, `select public.use_referral_code('${c}')`);
    expect(await errorOf(db, ID.custA, `select public.record_commission('${ID.vendorA2}', 29900, 'inv-1')`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.record_commission('${ID.vendorA2}', 0, 'inv-1')`)).toContain('invalid');
    expect(await errorOf(db, ID.master, `select public.record_commission('${ID.vendorA2}', 100, ' ')`)).toContain('reference');
    await as(db, ID.master, `select public.record_commission('${ID.vendorA2}', 29900, 'inv-1')`);
    await as(db, ID.master, `select public.record_commission('${ID.vendorA2}', 29900, 'inv-1')`); // same payment again: ignored
    expect(await as(db, ID.master, `select public.record_commission('${ID.vendorA}', 29900, 'inv-2') as id`)).toEqual([{ id: null }]); // nobody referred this provider
    expect(await as(db, ID.custA, 'select amount_minor, status from affiliate_commissions')).toEqual([{ amount_minor: 2990, status: 'pending' }]);
    expect(await as(db, ID.staffA, 'select 1 from affiliate_commissions')).toHaveLength(1);
    expect(await as(db, ID.custB, 'select 1 from affiliate_commissions')).toHaveLength(0);
    expect(await errorOf(db, ID.custA, 'update affiliate_commissions set amount_minor = 99999')).not.toBeNull();
    expect(await as(db, ID.master, `select public.mark_commissions_paid('${ID.custA}') as p`)).toEqual([{ p: 0 }]); // pending cannot be paid
    expect(await errorOf(db, ID.custA, `select public.approve_commissions('${ID.custA}')`)).toContain('only the master');
    expect(await as(db, ID.master, `select public.approve_commissions('${ID.custA}') as p`)).toEqual([{ p: 2990 }]);
    expect(await as(db, ID.master, `select public.mark_commissions_paid('${ID.custA}') as p`)).toEqual([{ p: 2990 }]);
    expect(await as(db, ID.master, `select public.mark_commissions_paid('${ID.custA}') as p`)).toEqual([{ p: 0 }]);
    const [{ id } = { id: '' }] = await as<{ id: string }>(db, ID.master, 'select id from affiliate_commissions');
    expect(await errorOf(db, ID.master, `select public.void_commission('${id}')`)).toContain('already paid');
  });
  it('a rate of zero accrues nothing', async () => {
    await unapprove();
    const c = await apply(ID.custA);
    await approve(ID.custA, 0);
    await as(db, ID.vendorA2, `select public.use_referral_code('${c}')`);
    expect(await as(db, ID.master, `select public.record_commission('${ID.vendorA2}', 29900, 'inv-1') as id`)).toEqual([{ id: null }]);
  });
});
''')

p.create("packages/types/src/admin.test.ts", r'''import { describe, expect, it } from 'vitest';
import { friendlyOrderError } from './orderView';

describe('admin and affiliate error messages', () => {
  it('turns database errors into plain words', () => {
    expect(friendlyOrderError('only the master account can approve affiliates')).toBe('Only the master account can do this');
    expect(friendlyOrderError('rate must be between 0 and 20 percent')).toMatch(/0% and 20%/);
    expect(friendlyOrderError('code not found')).toMatch(/not found/);
    expect(friendlyOrderError('not allowed')).toMatch(/do not have access/);
    expect(friendlyOrderError('user not found')).toMatch(/phone number/);
  });
  it('never shows raw database text', () => {
    expect(friendlyOrderError('duplicate key value violates unique constraint "affiliates_code_key"')).toBe('Something went wrong. Please try again');
  });
});
''')

p.replace_once("packages/types/src/orderView.ts", r'''    [/invalid price/i, 'Check the price of your services'],
    [/not linked to a franchise/i, 'Your account is not linked to a city yet. Please contact support'],
  ];
  const missing = /shop is not ready: add your (.+)/i.exec(message);
''', r'''    [/invalid price/i, 'Check the price of your services'],
    [/not linked to a franchise/i, 'Your account is not linked to a city yet. Please contact support'],
    [/only the master account/i, 'Only the master account can do this'],
    [/this role cannot be set here|this account type cannot be changed/i, 'This account type cannot be changed here'],
    [/franchise not found/i, 'Choose a franchise first'],
    [/user not found/i, 'No account was found with that phone number'],
    [/rate must be between/i, 'The commission rate must be between 0% and 20%'],
    [/code not found/i, 'That code was not found. Check it and try again'],
    [/you cannot use your own code/i, 'You cannot use your own code'],
    [/already used a code/i, 'You already used a code'],
    [/only providers can use an affiliate code/i, 'Only provider accounts can use an affiliate code'],
    [/before your shop is approved/i, 'Codes can only be used before your shop is approved'],
    [/commission not found or already paid/i, 'That commission was not found or is already paid'],
    [/invalid payment amount|payment reference is required/i, 'Enter the payment amount and its reference'],
    [/affiliate not found/i, 'That affiliate was not found'],
    [/^not allowed$/i, 'You do not have access to this page'],
  ];
  const missing = /shop is not ready: add your (.+)/i.exec(message);
''')

p.create("supabase/migrations/0007_rewards_affiliates_admin.sql", r'''-- 0007: rewards (coins), affiliates and referrals, and the master/franchise admin functions the website uses.
-- Everything money-like is written only by functions below; apps and the website cannot insert into these tables directly.

-- ===== Master manages franchises and who runs them =====
create policy franchises_master_write on franchises for all to authenticated
  using (app.is_master()) with check (app.is_master());

-- Master gives someone a franchise-staff, affiliate or customer role. Providers and the master account itself are never changed here.
create function public.set_user_role(p_user uuid, p_role app.user_role, p_franchise uuid) returns void
language plpgsql security definer set search_path = public as $$
declare target profiles%rowtype;
begin
  if not app.is_master() then raise exception 'only the master account can change roles'; end if;
  if p_role not in ('franchise', 'affiliate', 'customer') then raise exception 'this role cannot be set here'; end if;
  select * into target from profiles where id = p_user;
  if target.id is null then raise exception 'user not found'; end if;
  if target.role not in ('customer', 'franchise', 'affiliate') then raise exception 'this account type cannot be changed'; end if;
  if p_role = 'franchise' then
    if p_franchise is null or not exists (select 1 from franchises where id = p_franchise and not is_master) then raise exception 'franchise not found'; end if;
    update profiles set role = 'franchise', franchise_id = p_franchise where id = p_user;
  else
    update profiles set role = p_role where id = p_user;
  end if;
end $$;

-- ===== Rewards =====
-- One active rule per action and audience. The Master creates the COIN token type and the rules in the admin website.
create unique index reward_rules_one_active on reward_rules (action, audience) where active;

-- Gives coins for an action if an active rule says so. Honours once_per_user and daily_cap (max awards per day, UTC).
-- Does nothing when no COIN token type exists yet, so rewards are off until the Master turns them on.
create function app.award(p_user uuid, p_action text, p_audience text) returns void
language plpgsql security definer set search_path = public as $$
declare coin uuid; r reward_rules%rowtype; tag text := 'reward:' || p_action;
begin
  select id into coin from token_types where code = 'COIN' and earnable;
  if coin is null then return; end if;
  select * into r from reward_rules where active and action = p_action and audience = p_audience;
  if r.id is null or r.coins <= 0 then return; end if;
  if r.once_per_user and exists (select 1 from token_ledger where user_id = p_user and reason = tag) then return; end if;
  if r.daily_cap is not null and (select count(*) from token_ledger where user_id = p_user and reason = tag and created_at >= date_trunc('day', now())) >= r.daily_cap then return; end if;
  insert into token_ledger (user_id, token_type_id, amount, fiat_value_minor, reason) values (p_user, coin, r.coins, 0, tag);
end $$;
revoke all on function app.award(uuid, text, text) from public, anon, authenticated;

-- ===== Affiliates and referrals (docs/MASTER_PLAN.md: the Master approves affiliates; providers who sign up with a code are linked
-- to the affiliate; when they pay a subscription the affiliate earns a commission that is pending, then approved, then paid manually) =====
create table affiliates (
  id uuid primary key references profiles(id),
  franchise_id uuid not null references franchises(id),
  code text not null unique check (code ~ '^[A-Z0-9]{6,12}$'),
  approved boolean not null default false,                                       -- the code works only after the Master approves
  commission_bps integer not null default 0 check (commission_bps between 0 and 2000), -- 100 = 1%
  created_at timestamptz not null default now()
);
create table referrals (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  affiliate_id uuid not null references affiliates(id),
  referred_user_id uuid not null unique references profiles(id), -- first code used wins: one affiliate per sign-up
  created_at timestamptz not null default now(),
  check (affiliate_id <> referred_user_id)
);
create table affiliate_commissions (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  affiliate_id uuid not null references affiliates(id),
  referral_id uuid not null references referrals(id),
  source text not null unique,                 -- the payment this came from (for example an invoice id): one commission per payment
  payment_minor integer not null check (payment_minor > 0),
  amount_minor integer not null check (amount_minor > 0),
  status text not null default 'pending' check (status in ('pending', 'approved', 'paid', 'void')),
  created_at timestamptz not null default now(),
  approved_at timestamptz,
  paid_at timestamptz
);
alter table affiliates enable row level security;
alter table referrals enable row level security;
alter table affiliate_commissions enable row level security;

create policy affiliates_read on affiliates for select to authenticated
  using (id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy referrals_read on referrals for select to authenticated
  using (affiliate_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy commissions_read on affiliate_commissions for select to authenticated
  using (affiliate_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
revoke insert, update, delete on affiliates, referrals, affiliate_commissions from authenticated;
grant select on affiliates, referrals, affiliate_commissions to authenticated;

-- Anyone in a franchise can apply. Returns their code; calling again returns the same code. It works once the Master approves.
create function public.apply_affiliate() returns text language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; new_code text; tries integer := 0;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.franchise_id is null then raise exception 'only people in a franchise can become affiliates'; end if;
  select code into new_code from affiliates where id = caller;
  if new_code is not null then return new_code; end if;
  loop
    new_code := upper(substr(md5(random()::text || clock_timestamp()::text || caller::text), 1, 8));
    begin
      insert into affiliates (id, franchise_id, code) values (caller, me.franchise_id, new_code);
      return new_code;
    exception when unique_violation then
      tries := tries + 1;
      if tries > 5 then raise exception 'could not create a code, please try again'; end if;
    end;
  end loop;
end $$;

-- The Master approves an affiliate and sets the commission rate (0 to 20 percent).
create function public.approve_affiliate(p_affiliate uuid, p_bps integer) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master account can approve affiliates'; end if;
  if p_bps is null or p_bps not between 0 and 2000 then raise exception 'rate must be between 0 and 20 percent'; end if;
  update affiliates set approved = true, commission_bps = p_bps where id = p_affiliate;
  if not found then raise exception 'affiliate not found'; end if;
end $$;

-- A provider who is not approved yet links themselves to an affiliate with the code. Same franchise only, never your own code, once.
create function public.use_referral_code(p_code text) returns void language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; aff affiliates%rowtype; v vendors%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  select * into v from vendors where id = caller;
  if me.id is null or v.id is null then raise exception 'only providers can use an affiliate code'; end if;
  select * into aff from affiliates where code = upper(trim(coalesce(p_code, ''))) and franchise_id = me.franchise_id and approved;
  if aff.id is null then raise exception 'code not found'; end if;
  if aff.id = caller then raise exception 'you cannot use your own code'; end if;
  if exists (select 1 from referrals where referred_user_id = caller) then raise exception 'you already used a code'; end if;
  if v.approved then raise exception 'codes can only be used before your shop is approved'; end if;
  insert into referrals (franchise_id, affiliate_id, referred_user_id) values (me.franchise_id, aff.id, caller);
end $$;

-- Called with the Master's rights when a referred provider pays a subscription (by hand now, by the payment webhook later).
-- Commission = payment x the affiliate's rate. One commission per payment source. Nothing happens for providers nobody referred.
create function public.record_commission(p_referred uuid, p_payment_minor integer, p_source text) returns uuid
language plpgsql security definer set search_path = public as $$
declare ref referrals%rowtype; aff affiliates%rowtype; amount integer; new_id uuid;
begin
  if not app.is_master() then raise exception 'only the master account can record commissions'; end if;
  if p_payment_minor is null or p_payment_minor <= 0 then raise exception 'invalid payment amount'; end if;
  if p_source is null or trim(p_source) = '' then raise exception 'a payment reference is required'; end if;
  select * into ref from referrals where referred_user_id = p_referred;
  if ref.id is null then return null; end if;
  select * into aff from affiliates where id = ref.affiliate_id;
  amount := floor(p_payment_minor::numeric * aff.commission_bps / 10000)::integer;
  if amount <= 0 then return null; end if;
  insert into affiliate_commissions (franchise_id, affiliate_id, referral_id, source, payment_minor, amount_minor)
  values (ref.franchise_id, ref.affiliate_id, ref.id, trim(p_source), p_payment_minor, amount)
  on conflict (source) do nothing returning id into new_id;
  return new_id;
end $$;

-- After the refund window the Master approves pending commissions, then records the payout once paid outside the app.
create function public.approve_commissions(p_affiliate uuid) returns integer language plpgsql security definer set search_path = public as $$
declare total integer;
begin
  if not app.is_master() then raise exception 'only the master account can approve commissions'; end if;
  with moved as (
    update affiliate_commissions set status = 'approved', approved_at = now() where affiliate_id = p_affiliate and status = 'pending' returning amount_minor
  ) select coalesce(sum(amount_minor), 0)::integer into total from moved;
  return total;
end $$;

create function public.mark_commissions_paid(p_affiliate uuid) returns integer language plpgsql security definer set search_path = public as $$
declare total integer;
begin
  if not app.is_master() then raise exception 'only the master account can record payouts'; end if;
  with moved as (
    update affiliate_commissions set status = 'paid', paid_at = now() where affiliate_id = p_affiliate and status = 'approved' returning amount_minor
  ) select coalesce(sum(amount_minor), 0)::integer into total from moved;
  return total;
end $$;

create function public.void_commission(p_commission uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master account can void commissions'; end if;
  update affiliate_commissions set status = 'void' where id = p_commission and status in ('pending', 'approved');
  if not found then raise exception 'commission not found or already paid'; end if;
end $$;

-- ===== When an order is done: coins for both sides (rules set by the Master) =====
create function app.on_order_done() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.status = 'done' and old.status is distinct from 'done' then
    perform app.award(new.customer_id, 'order_done', 'customer');
    perform app.award(new.vendor_id, 'order_done', 'vendor');
  end if;
  return new;
end $$;
create trigger orders_done_rewards after update of status on orders for each row execute function app.on_order_done();

-- ===== Numbers for the dashboards =====
-- Master passes null (all franchises) or one franchise id; franchise staff must pass their own.
create function public.franchise_stats(p_franchise uuid)
returns table (vendors_total integer, vendors_pending integer, vendors_approved integer, vendors_online integer, customers integer,
               orders_30d integer, orders_done_30d integer, gross_done_30d_minor bigint)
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
    (select coalesce(sum(o.locked_price_minor + o.approved_extras_minor), 0)::bigint from orders o where o.status = 'done' and o.created_at >= now() - interval '30 days' and (p_franchise is null or o.franchise_id = p_franchise));
end $$;

revoke all on function public.set_user_role(uuid, app.user_role, uuid) from public, anon;
revoke all on function public.apply_affiliate() from public, anon;
revoke all on function public.approve_affiliate(uuid, integer) from public, anon;
revoke all on function public.use_referral_code(text) from public, anon;
revoke all on function public.record_commission(uuid, integer, text) from public, anon;
revoke all on function public.approve_commissions(uuid) from public, anon;
revoke all on function public.mark_commissions_paid(uuid) from public, anon;
revoke all on function public.void_commission(uuid) from public, anon;
revoke all on function public.franchise_stats(uuid) from public, anon;
grant execute on function public.set_user_role(uuid, app.user_role, uuid) to authenticated;
grant execute on function public.apply_affiliate() to authenticated;
grant execute on function public.approve_affiliate(uuid, integer) to authenticated;
grant execute on function public.use_referral_code(text) to authenticated;
grant execute on function public.record_commission(uuid, integer, text) to authenticated;
grant execute on function public.approve_commissions(uuid) to authenticated;
grant execute on function public.mark_commissions_paid(uuid) to authenticated;
grant execute on function public.void_commission(uuid) to authenticated;
grant execute on function public.franchise_stats(uuid) to authenticated;
''')

p.apply()
