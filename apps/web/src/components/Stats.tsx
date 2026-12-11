'use client';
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
export const Stats = ({ franchiseId, refreshKey }: { franchiseId: string | null; refreshKey?: number }) => {
  const client = getClient();
  const { data, error } = useLoad<StatsRow[]>(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    return client.rpc('franchise_stats', { p_franchise: franchiseId });
  }, true, refreshKey);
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
