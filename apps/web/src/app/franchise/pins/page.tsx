'use client';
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
