import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { MIN_REVIEWS_FOR_AVERAGE } from '@lelelolo/discovery';
import { spacing } from '@lelelolo/tokens';
import { type OrderView, type Progress, type RatingStats, type VendorWidget } from '@lelelolo/types';
import { Button, EmptyState, OrderListItem, ProgressCard, SectionHeader, StatRow } from '@lelelolo/ui';
import { useApis, useAuth, useOrders } from '../state/AuthProvider';

const UPCOMING = 3;
const FINISHED: ReadonlySet<OrderView['status']> = new Set(['done', 'cancelled']);

const sameDay = (a: number, b: number): boolean => {
  const x = new Date(a);
  const y = new Date(b);
  return x.getFullYear() === y.getFullYear() && x.getMonth() === y.getMonth() && x.getDate() === y.getDate();
};

/** Jobs at a glance: still open, booked for today, and finished (orders have no "done at" time, so no daily earnings yet). */
export const jobStats = (orders: readonly OrderView[], nowMs: number) => ({
  active: orders.filter((o) => !FINISHED.has(o.status)).length,
  today: orders.filter((o) => !FINISHED.has(o.status) && o.bookedStartMs !== null && sameDay(o.bookedStartMs, nowMs)).length,
  done: orders.filter((o) => o.status === 'done').length,
});

/** The next booked jobs, soonest first. */
export const upcomingOrders = (orders: readonly OrderView[], nowMs: number, limit = UPCOMING): OrderView[] =>
  orders
    .filter((o) => !FINISHED.has(o.status) && o.bookedStartMs !== null && o.bookedStartMs >= nowMs - 60 * 60 * 1000)
    .sort((a, b) => (a.bookedStartMs ?? 0) - (b.bookedStartMs ?? 0))
    .slice(0, limit);

const Today = () => {
  const t = useT();
  const router = useRouter();
  const { orders } = useOrders();
  const s = jobStats(orders ?? [], Date.now());
  return (
    <View style={{ gap: spacing.md }}>
      <SectionHeader title={t('vhome.jobs')} actionLabel={t('home.seeAll')} onAction={() => router.push('/orders')} />
      <StatRow stats={[{ label: t('vhome.active'), value: String(s.active) }, { label: t('vhome.today'), value: String(s.today) }, { label: t('vhome.done'), value: String(s.done) }]} />
    </View>
  );
};

const NewRequests = ({ online }: { online: boolean }) => {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const [count, setCount] = useState<number | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  useFocusEffect(useCallback(() => {
    if (!apis || !online) { setCount(null); return undefined; }
    let alive = true;
    void apis.requests.openForVendor().then((r) => {
      if (!alive) return;
      if (r.ok) { setCount(r.data.filter((q) => q.myOfferStatus === null).length); setProblem(null); } else setProblem(r.message);
    });
    return () => { alive = false; };
  }, [apis, online]));
  if (!online) return <EmptyState title={t('vhome.requests')} help={t('vhome.goOnline')} />;
  return (
    <EmptyState
      title={t('vhome.requests')}
      help={problem ?? (count === null ? t('common.loading') : count === 0 ? t('vhome.noRequests') : t('vhome.waiting', { n: count }))}
      actionLabel={t('vhome.seeJobs')}
      onAction={() => router.push('/requests')}
    />
  );
};

const Upcoming = () => {
  const t = useT();
  const router = useRouter();
  const { orders } = useOrders();
  const next = upcomingOrders(orders ?? [], Date.now());
  return (
    <View style={{ gap: spacing.md }}>
      <SectionHeader title={t('vhome.upcoming')} />
      {next.length === 0 ? <EmptyState title={t('vhome.noUpcoming')} /> : next.map((o) => (
        <OrderListItem key={o.id} order={o} title={t('vo.itemTitle')} onPress={() => router.push({ pathname: '/orders/[id]', params: { id: o.id } })} />
      ))}
    </View>
  );
};

const Rating = () => {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { userId } = useAuth();
  const [stats, setStats] = useState<RatingStats | null>(null);
  useFocusEffect(useCallback(() => {
    if (!apis || !userId) return undefined;
    let alive = true;
    void apis.reviews.stats(userId).then((r) => { if (alive && r.ok) setStats(r.data); });
    return () => { alive = false; };
  }, [apis, userId]));
  if (!stats) return null;
  const shown = stats.average !== null && stats.count >= MIN_REVIEWS_FOR_AVERAGE;
  return (
    <View style={{ gap: spacing.md }}>
    <EmptyState
      title={t('vhome.rating')}
      help={shown ? t('vhome.ratingValue', { avg: (Math.round((stats.average ?? 0) * 10) / 10).toFixed(1), n: stats.count }) : t('vhome.ratingNew', { n: stats.count, min: MIN_REVIEWS_FOR_AVERAGE })}
      actionLabel={t('vhome.seeReviews')}
      onAction={() => router.push('/reviews')}
    />
    <Button label={t('rank.title')} variant="secondary" onPress={() => router.push('/my-ranking')} />
    </View>
  );
};

const Coins = () => {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { userId } = useAuth();
  const [progress, setProgress] = useState<Progress | null>(null);
  useFocusEffect(useCallback(() => {
    if (!apis || !userId) return undefined;
    let alive = true;
    void apis.rewards.progress().then((r) => { if (alive && r.ok) setProgress(r.data); });
    return () => { alive = false; };
  }, [apis, userId]));
  if (!progress) return null;
  return (
    <View style={{ gap: spacing.sm }}>
      <ProgressCard progress={progress} />
      <Button label={t('home.seeRewards')} variant="secondary" onPress={() => router.push('/rewards')} />
    </View>
  );
};

/** One vendor home widget. The list and order come from the admin (website: Widgets). */
export const VendorWidgetView = ({ kind, online }: { kind: VendorWidget; online: boolean }) => {
  switch (kind) {
    case 'today': return <Today />;
    case 'new_requests': return <NewRequests online={online} />;
    case 'upcoming_orders': return <Upcoming />;
    case 'rating': return <Rating />;
    case 'coins': return <Coins />;
    default: {
      const unknown: never = kind;
      return unknown;
    }
  }
};
