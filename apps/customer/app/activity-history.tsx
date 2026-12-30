import { useRouter } from 'expo-router';
import { useMemo, useState } from 'react';
import { ScrollView, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { spacing, nativeText } from '@lelelolo/tokens';
import { orderStatusText } from '@lelelolo/types';
import { ActivityRow, Chip, EmptyState, Screen } from '@lelelolo/ui';
import { useActivityRows } from '../src/state/useActivityRows';

/** Activity History (Grab IMG_5773): every order, with Chips to show one service at a time. */
export default function ActivityHistory() {
  const router = useRouter();
  const t = useT();
  const { rows, orders, error, categories } = useActivityRows();
  const [categoryId, setCategoryId] = useState<string | null>(null);
  // Only services the person has ordered from get a Chip.
  const used = useMemo(() => categories.filter((c) => rows.some((r) => r.categoryId === c.id)), [categories, rows]);
  const shown = categoryId === null ? rows : rows.filter((r) => r.categoryId === categoryId);
  return (
    <Screen scroll>
      {used.length > 1 ? (
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.sm }}>
          <Chip label={t('activity.all')} selected={categoryId === null} onPress={() => setCategoryId(null)} />
          {used.map((c) => <Chip key={c.id} label={c.name} selected={categoryId === c.id} onPress={() => setCategoryId(c.id)} />)}
        </ScrollView>
      ) : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {orders && orders.length === 0 ? <EmptyState title={t('orders.empty')} help={t('activity.emptyHelp')} /> : null}
      <View>
        {shown.map((r) => (
          <ActivityRow
            key={r.order.id}
            icon={r.icon}
            title={r.title}
            amount={r.amount}
            when={r.when}
            status={orderStatusText(r.order)}
            onPress={() => router.push({ pathname: '/orders/[id]', params: { id: r.order.id } })}
            rebookLabel={r.finished ? t('activity.rebook') : undefined}
            onRebook={() => router.push({ pathname: '/order/[vendorId]', params: { vendorId: r.order.vendorId, name: r.title } })}
          />
        ))}
      </View>
    </Screen>
  );
}
