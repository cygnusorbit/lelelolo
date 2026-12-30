import { useFocusEffect } from 'expo-router';
import { useCallback, useMemo } from 'react';
import { formatMoney, formatLocalDateTime, formatOrderTime, sortOrdersForInbox, utcOffsetMinutes, type OrderView } from '@lelelolo/types';
import { useT } from '@lelelolo/i18n';
import type { IconName } from '@lelelolo/ui';
import { useCatalog } from '../data/useCatalog';
import { categoryIcon } from '../home/categoryIcon';
import { useAuth, useOrders } from './session';

export type ActivityRowData = { order: OrderView; title: string; categoryId: string | null; icon: IconName; when: string; amount: string; finished: boolean };

/** The customer's orders as Activity rows (open first, then newest), named by shop. Reloads when the screen comes into view. */
export const useActivityRows = () => {
  const t = useT();
  const { status } = useAuth();
  const { orders, error, reload, configured } = useOrders();
  const { vendors, categories } = useCatalog();
  useFocusEffect(useCallback(() => { void reload(); }, [reload]));
  const rows = useMemo<ActivityRowData[]>(() => {
    const shops = new Map(vendors.map((v) => [v.id, v]));
    const cats = new Map(categories.map((c) => [c.id, c]));
    return sortOrdersForInbox(orders ?? []).map((order) => {
      const shop = shops.get(order.vendorId);
      const cat = shop ? cats.get(shop.categoryId) : undefined;
      return {
        order,
        title: shop?.name ?? t('orders.itemTitle'),
        categoryId: shop?.categoryId ?? null,
        icon: categoryIcon(cat?.name ?? '', cat?.icon),
        when: formatOrderTime(order) ?? formatLocalDateTime(order.createdAtMs, utcOffsetMinutes(order.timeZone, order.createdAtMs)),
        amount: formatMoney(order.totalMinor, order.currency),
        finished: order.status === 'done' || order.status === 'cancelled',
      };
    });
  }, [orders, vendors, categories, t]);
  return { rows, orders, error, reload, configured, status, categories };
};
