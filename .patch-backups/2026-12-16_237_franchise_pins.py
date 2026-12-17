"""Patch 237: Franchise pins (migration 0070)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("237_franchise_pins")
p.replace_once("packages/db-tests/src/harness.ts", "  await db.exec(migration('0069_sponsored_country.sql'));", "  await db.exec(migration('0069_sponsored_country.sql'));\n  await db.exec(migration('0070_franchise_pins.sql'));")
p.create("packages/db-tests/src/franchisePins.test.ts", """import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const pinnedFor = async (who: string, vendor: string) => (await as<{ r: { id: string; pinned: boolean }[] }>(db, who, 'select public.search_ranks() as r'))[0]!.r.find((x) => x.id === vendor)?.pinned;
beforeEach(async () => { db = await makeDb(); });

describe('franchise pins', () => {
  it('staff pin their own territory vendors; only customers of that territory see the pin', async () => {
    expect(await pinnedFor(ID.custA, ID.vendorA)).toBe(false);
    expect(await errorOf(db, ID.staffA, `select public.set_franchise_pin('${ID.vendorA}', true)`)).toBeNull();
    expect(await pinnedFor(ID.custA, ID.vendorA)).toBe(true);
    expect(await pinnedFor(ID.custB, ID.vendorA)).toBe(false); // another territory
    const list = await as<{ vendor_id: string; pinned: boolean }>(db, ID.staffA, 'select vendor_id, pinned from public.franchise_pin_list()');
    expect(list.find((r) => r.vendor_id === ID.vendorA)?.pinned).toBe(true);
    expect(list.some((r) => r.vendor_id === ID.vendorB)).toBe(false);
    expect(await errorOf(db, ID.staffA, `select public.set_franchise_pin('${ID.vendorA}', false)`)).toBeNull();
    expect(await pinnedFor(ID.custA, ID.vendorA)).toBe(false);
  });
  it('only staff of that franchise, only its vendors, and within the limit', async () => {
    expect(await errorOf(db, ID.custA, `select public.set_franchise_pin('${ID.vendorA}', true)`)).toContain('only franchise staff');
    expect(await errorOf(db, ID.master, `select public.set_franchise_pin('${ID.vendorA}', true)`)).toContain('only franchise staff');
    expect(await errorOf(db, ID.staffA, `select public.set_franchise_pin('${ID.vendorB}', true)`)).toContain('vendor not found');
    expect(await errorOf(db, ID.staffA, `select * from public.set_max_franchise_pins(1)`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.set_max_franchise_pins(1)`)).toBeNull();
    expect(await errorOf(db, ID.staffA, `select public.set_franchise_pin('${ID.vendorA}', true)`)).toBeNull();
    expect(await errorOf(db, ID.staffA, `select public.set_franchise_pin('${ID.vendorA2}', true)`)).toContain('pin limit reached');
    const log = await as<{ action: string }>(db, ID.master, `select action from ranking_log`);
    expect(log.map((l) => l.action)).toContain('pin');
  });
});
""")
R = "apps/web/src/app/admin/ranking/page.tsx"
p.replace_once(R, "max_pins: number;", "max_pins: number; max_franchise_pins: number;")
p.replace_once(R, "max_sponsored').single()", "max_sponsored, max_franchise_pins').single()")
p.replace_once(R, "  const [maxSponsored, setMaxSponsored] = useState('');", "  const [maxSponsored, setMaxSponsored] = useState('');\n  const [maxFranchisePins, setMaxFranchisePins] = useState('');")
p.replace_once(R, "    if (s) setMaxSponsored(String(s.max_sponsored));", "    if (s) { setMaxSponsored(String(s.max_sponsored)); setMaxFranchisePins(String(s.max_franchise_pins)); }")
p.replace_once(R, "  const saveMaxSponsored = ", "  const saveMaxFranchisePins = () => { if (client) void run(async () => client.rpc('set_max_franchise_pins', { p_max: Number(maxFranchisePins) }), 'Limit saved', refresh); };\n  const saveMaxSponsored = ")
p.replace_once(R, "      <Card title=\"Sponsored vendors\">", """      <Card title="Franchise pins">
        <Muted>Each franchise can pin its own vendors (website: My franchise, Pinned vendors). A franchise pin shows first only to customers of that franchise's territory. Your Pinned vendors above work for everyone.</Muted>
        <Row>
          <Field label="Most pins per franchise" value={maxFranchisePins} onChange={(x) => setMaxFranchisePins(x.replace(/[^0-9]/g, ''))} inputMode="numeric" maxLength={2} />
          <Button label="Save limit" variant="secondary" onClick={saveMaxFranchisePins} disabled={busy || maxFranchisePins === ''} />
        </Row>
      </Card>
      <Card title="Sponsored vendors">""")
p.replace_once("apps/web/src/lib/nav.ts", "  { href: '/franchise/pro', label: 'Vendors and Pro', area: 'franchise', group: 'Vendors' },", "  { href: '/franchise/pro', label: 'Vendors and Pro', area: 'franchise', group: 'Vendors' },\n  { href: '/franchise/pins', label: 'Pinned vendors', area: 'franchise', group: 'Vendors' },")
p.create("apps/web/src/app/franchise/pins/page.tsx", """'use client';
import { Shell } from '../../../components/Shell';
import { Card, Muted, Notice, Switch, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Row = { vendor_id: string; shop_name: string; score: number; stars: number; review_count: number; pinned: boolean; pinned_by_master: boolean };

/** Franchise staff: pin vendors of their own territory. They show first to customers of this territory. The number allowed is set by the Master (Ranking). */
export default function FranchisePins() {
  const client = getClient();
  const list = useLoad<Row[]>(async () => (client ? client.rpc('franchise_pin_list') : { data: null, error: { message: 'not connected' } }));
  const { busy, message, run } = useAction();
  const pin = (id: string, pinned: boolean) => { if (client) void run(async () => client.rpc('set_franchise_pin', { p_vendor: id, p_pinned: pinned }), pinned ? 'Vendor pinned' : 'Vendor unpinned', list.reload); };
  return (
    <Shell area="franchise" title="Pinned vendors">
      <Card title="Pinned vendors">
        <Muted>Pinned vendors show first to customers of your territory. You can pin only a few; the Master sets how many. Use the switch to pin or unpin.</Muted>
        {list.error ? <Notice kind="error">{list.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Table head={['Vendor', 'Score', 'Stars', 'Reviews', 'Pinned']} empty="No vendors in your territory yet." loading={list.loading}
          rows={(list.data ?? []).map((r) => [r.shop_name, String(r.score), r.review_count === 0 ? '—' : String(r.stars), String(r.review_count), <Switch key={r.vendor_id} label={r.pinned_by_master ? 'Pinned by the Master' : 'Pinned'} value={r.pinned || r.pinned_by_master} onChange={(next) => pin(r.vendor_id, next)} disabled={busy || r.pinned_by_master} />])} />
      </Card>
    </Shell>
  );
}
""")
p.replace_once("docs/MASTER_PLAN.md", "**Pinned vendors** (Pin, Unpin), **Recommended** (sort) | Website, Admin, Ranking: the Master sets", "**Pinned vendors** (Pin, Unpin), **Recommended** (sort) | Website, My franchise, Pinned vendors: franchise staff pin a few vendors of their own territory (the Master sets how many, Ranking, Franchise pins); they show first only to customers of that territory. Website, Admin, Ranking: the Master sets")
p.replace_once("docs/STATUS.md", "- Leaderboard screen (patches 235 and 236,", "- Franchise pins (patch 237, migration 0070; apply to TEST pending): franchise staff pin up to a Master-set number (default 3) of their own territory's vendors on My franchise, Pinned vendors; the pin shows first only to customers of that territory; Master pins stay everywhere. Not verified in a browser or on a phone.\n- Leaderboard screen (patches 235 and 236,")
p.replace_once("docs/TEST_CHECKLIST.md", "85. [ ] Customer app, Account, Leaderboard:", "86. [ ] Website, My franchise, Pinned vendors (as franchise staff): switch a vendor on; a customer of that territory sees it first in Recommended, a customer of another territory does not. Pinning over the limit shows a clear message. Master sets the limit in Admin, Ranking, Franchise pins.\n85. [ ] Customer app, Account, Leaderboard:")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Franchise pins (migration 0070): franchise staff pin a few vendors of their own territory, shown first to that territory's customers\n")
p.apply()
