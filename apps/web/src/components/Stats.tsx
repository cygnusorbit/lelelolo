'use client';
import { spacing } from '@lelelolo/tokens';
import { formatTotals, type MoneyTotals } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
import { useLoad } from '../lib/useLoad';
import { Notice, StatCard, StatGrid } from './ui';

type StatsRow = { vendors_total: number; vendors_pending: number; vendors_approved: number; vendors_online: number; customers: number; orders_30d: number; orders_done_30d: number; gross_done_30d: MoneyTotals };

/** Numbers for one franchise, or for every franchise when `franchiseId` is null (master only). The database refuses anyone else. */
export const Stats = ({ franchiseId, refreshKey }: { franchiseId: string | null; refreshKey?: number }) => {
  const client = getClient();
  const { data, error } = useLoad<StatsRow[]>(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    return client.rpc('franchise_stats', { p_franchise: franchiseId });
  }, true, refreshKey);
  const s = data?.[0];
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: spacing.md }}>
      {error ? <Notice kind="error">{error}</Notice> : null}
      {s ? (
        <StatGrid>
          <StatCard label="Vendors" value={String(s.vendors_total)} />
          <StatCard label="Waiting for approval" value={String(s.vendors_pending)} tone={s.vendors_pending > 0 ? 'warning' : 'muted'} hint={s.vendors_pending > 0 ? 'Needs a decision' : 'Nothing waiting'} />
          <StatCard label="Approved" value={String(s.vendors_approved)} tone="success" />
          <StatCard label="Online now" value={String(s.vendors_online)} tone="success" />
          <StatCard label="Customers" value={String(s.customers)} />
          <StatCard label="Orders, last 30 days" value={String(s.orders_30d)} hint="Last 30 days" tone="muted" />
          <StatCard label="Done, last 30 days" value={String(s.orders_done_30d)} hint="Last 30 days" tone="success" />
          <StatCard label="Value done, last 30 days" value={formatTotals(s.gross_done_30d)} hint="Last 30 days" tone="muted" />
        </StatGrid>
      ) : error ? null : <Notice kind="info">Loading…</Notice>}
    </div>
  );
};
