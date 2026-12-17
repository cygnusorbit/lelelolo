"""Patch 220: ranking phase 1 (migration 0062): Recommended sort, score and pins in the apps, Master Ranking page."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("220_ranking")
S = "packages/discovery/src/search.ts"
p.replace_once(S, "  boostPercent?: number;\n};", "  boostPercent?: number;\n  /** 0 to 100 score from the Master's ranking (migration 0062). Missing means the ranking has not loaded. */\n  rankScore?: number;\n  /** The Master pinned this vendor to the top of the front page. */\n  pinned?: boolean;\n};")
p.replace_once(S, "export type SortKey = 'nearest' | 'top_rated' | 'lowest_price';", "export type SortKey = 'recommended' | 'nearest' | 'top_rated' | 'lowest_price';\n\n/** In Recommended, each km away costs this many score points, so a much closer vendor can still beat a slightly better one far away. */\nexport const DISTANCE_POINTS_PER_KM = 2;")
p.replace_once(S, "  if (sort === 'nearest') return rankDistance", """  if (sort === 'recommended') {
    // Pinned first, then boosted (Sponsored), then score with distance still counting.
    const value = (v: SearchResult): number => (v.rankScore ?? 0) - (v.distanceM / 1000) * DISTANCE_POINTS_PER_KM;
    return Number(b.pinned === true) - Number(a.pinned === true) || Number((b.boostPercent ?? 0) > 0) - Number((a.boostPercent ?? 0) > 0) || value(b) - value(a) || a.distanceM - b.distanceM || tie;
  }
  if (sort === 'nearest') return rankDistance""")
R = "packages/discovery/src/rows.ts"
p.replace_once(R, "export const CategoryRowSchema", "export const RankRowSchema = z.object({ id: z.string().uuid(), score: z.coerce.number(), pinned: z.boolean() });\nexport const CategoryRowSchema")
p.replace_once(R, "  boost: { percent: number; ids: readonly string[] } = { percent: 0, ids: [] },\n): VendorListing[] => {", "  boost: { percent: number; ids: readonly string[] } = { percent: 0, ids: [] },\n  ranks: readonly z.infer<typeof RankRowSchema>[] = [],\n): VendorListing[] => {\n  const rank = new Map(ranks.map((r) => [r.id, r] as const));")
p.replace_once(R, "boostPercent: boosted.has(v.id) ? boost.percent : 0,\n", "boostPercent: boosted.has(v.id) ? boost.percent : 0,\n      rankScore: rank.get(v.id)?.score, pinned: rank.get(v.id)?.pinned === true,\n")
U = "apps/customer/src/data/useCatalog.ts"
p.replace_once(U, "const [v, o, c, r, b] = await Promise.all([", "const [v, o, c, r, b, k] = await Promise.all([")
p.replace_once(U, "        client.rpc('search_boost'),\n", "        client.rpc('search_boost'),\n        client.rpc('search_ranks'),\n")
p.replace_once(U, "const boostRow = BoostSchema.safeParse(b.data);", "const rankRows = z.array(RankRowSchema).safeParse(k.data);\n      const boostRow = BoostSchema.safeParse(b.data);")
p.replace_once(U, "boost), categories:", "boost, !k.error && rankRows.success ? rankRows.data : []), categories:")
p.replace_once(U, "import { CategoryRowSchema, OfferPriceRowSchema,", "import { CategoryRowSchema, OfferPriceRowSchema, RankRowSchema,")
p.replace_once("apps/customer/src/state/useLookAround.ts", "useState<SortKey>('nearest')", "useState<SortKey>('recommended')")
Q = "apps/customer/src/components/QuickChips.tsx"
p.replace_once(Q, "onSort(sort === 'top_rated' ? 'nearest' : 'top_rated')", "onSort(sort === 'top_rated' ? 'recommended' : 'top_rated')")
p.replace_once(Q, "onSort(sort === 'lowest_price' ? 'nearest' : 'lowest_price')", "onSort(sort === 'lowest_price' ? 'recommended' : 'lowest_price')")
p.replace_once("apps/customer/src/components/FilterPanel.tsx", "  { key: 'nearest', label: 'f.nearest' },", "  { key: 'recommended', label: 'f.recommended' },\n  { key: 'nearest', label: 'f.nearest' },")
p.replace_once("packages/i18n/src/messages/en.ts", "  'f.nearest': 'Nearest',", "  'f.recommended': 'Recommended',\n  'f.nearest': 'Nearest',")
p.replace_once("packages/i18n/src/messages/th.ts", "  'f.nearest': 'ใกล้ที่สุด',", "  'f.recommended': 'แนะนำ',\n  'f.nearest': 'ใกล้ที่สุด',")
p.replace_once("apps/web/src/lib/nav.ts", "  { href: '/admin/plans',", "  { href: '/admin/ranking', label: 'Ranking', area: 'master', group: 'Catalogue and pricing' },\n  { href: '/admin/plans',")
p.create("apps/web/src/app/admin/ranking/page.tsx", """'use client';
import { useEffect, useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, Muted, Notice, Row, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Settings = { weight_stars: number; weight_completed: number; weight_cancel_penalty: number; new_vendor_bonus: number; new_vendor_days: number; completed_cap: number; max_pins: number };
type Preview = { vendor_id: string; shop_name: string; score: number; pinned: boolean };
type Entry = { id: string; created_at: string; action: string };

export default function Ranking() {
  const client = getClient();
  const settings = useLoad<Settings>(async () => (client ? client.from('ranking_settings').select('weight_stars, weight_completed, weight_cancel_penalty, new_vendor_bonus, new_vendor_days, completed_cap, max_pins').single() : { data: null, error: { message: 'not connected' } }));
  const preview = useLoad<Preview[]>(async () => (client ? client.rpc('ranking_preview') : { data: null, error: { message: 'not connected' } }));
  const log = useLoad<Entry[]>(async () => (client ? client.from('ranking_log').select('id, created_at, action').order('created_at', { ascending: false }).limit(20) : { data: null, error: { message: 'not connected' } }));
  const [v, setV] = useState({ stars: '', completed: '', cancel: '', bonus: '', days: '', cap: '', pins: '' });
  const { busy, message, run } = useAction();
  useEffect(() => {
    const s = settings.data;
    if (s) setV({ stars: String(s.weight_stars), completed: String(s.weight_completed), cancel: String(s.weight_cancel_penalty), bonus: String(s.new_vendor_bonus), days: String(s.new_vendor_days), cap: String(s.completed_cap), pins: String(s.max_pins) });
  }, [settings.data]);
  const set = (key: keyof typeof v) => (value: string) => setV({ ...v, [key]: value.replace(/[^0-9]/g, '') });
  const refresh = async () => { await Promise.all([settings.reload(), preview.reload(), log.reload()]); };
  const save = () => {
    if (!client) return;
    const n = (x: string) => Number(x);
    void run(async () => client.rpc('set_ranking_settings', { p_stars: n(v.stars), p_completed: n(v.completed), p_cancel: n(v.cancel), p_bonus: n(v.bonus), p_bonus_days: n(v.days), p_cap: n(v.cap), p_max_pins: n(v.pins) }), 'Ranking saved', refresh);
  };
  const pin = (id: string, pinned: boolean) => { if (client) void run(async () => client.rpc('set_vendor_pin', { p_vendor: id, p_pinned: pinned }), pinned ? 'Vendor pinned' : 'Vendor unpinned', refresh); };

  return (
    <Shell area="master" title="Ranking">
      <Card title="Score weights">
        <Muted>Each vendor gets a score from 0 to 100: stars (smoothed, so one review cannot decide it), finished jobs up to the cap, minus a penalty for cancellations (counted once a vendor has 5 or more finished or cancelled jobs), plus a bonus while the vendor is new. The weights are the most points each part can add or remove. The Recommended sort in the app uses this score, with distance still counting.</Muted>
        {settings.error ? <Notice kind="error">{settings.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Row>
          <Field label="Stars (points)" value={v.stars} onChange={set('stars')} inputMode="numeric" maxLength={3} />
          <Field label="Finished jobs (points)" value={v.completed} onChange={set('completed')} inputMode="numeric" maxLength={3} />
          <Field label="Finished jobs for full points" value={v.cap} onChange={set('cap')} inputMode="numeric" maxLength={4} />
          <Field label="Cancellation penalty (points)" value={v.cancel} onChange={set('cancel')} inputMode="numeric" maxLength={3} />
        </Row>
        <Row>
          <Field label="New vendor bonus (points)" value={v.bonus} onChange={set('bonus')} inputMode="numeric" maxLength={3} />
          <Field label="New vendor for (days)" value={v.days} onChange={set('days')} inputMode="numeric" maxLength={3} />
          <Field label="Most pinned vendors" value={v.pins} onChange={set('pins')} inputMode="numeric" maxLength={2} />
        </Row>
        <Row><Button label="Save ranking" onClick={save} disabled={busy || !client} /></Row>
      </Card>

      <Card title="Pinned vendors and preview">
        <Muted>Pinned vendors appear first on the front page, above boosted and scored vendors. Everyone else follows by score. The list below is the order before distance is counted.</Muted>
        {preview.error ? <Notice kind="error">{preview.error}</Notice> : null}
        <Table head={['Vendor', 'Score', 'Pinned', '']} empty="No approved vendors yet." loading={preview.loading}
          rows={(preview.data ?? []).map((r) => [r.shop_name, String(r.score), r.pinned ? 'Pinned' : '—', <Button key={r.vendor_id} label={r.pinned ? 'Unpin' : 'Pin'} variant="secondary" onClick={() => pin(r.vendor_id, !r.pinned)} disabled={busy} />])} />
      </Card>

      <Card title="Recent changes">
        <Table head={['When', 'Change']} empty="No changes yet." loading={log.loading} rows={(log.data ?? []).map((e) => [new Date(e.created_at).toLocaleString(), e.action === 'settings' ? 'Weights changed' : e.action === 'pin' ? 'Vendor pinned' : 'Vendor unpinned'])} />
      </Card>
    </Shell>
  );
}
""")
p.apply()
