import { useEffect, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import type { OrderView } from '@lelelolo/types';
import { Card } from '@lelelolo/ui';
import { useApis } from '../state/session';

/** When the vendor gave the order to a Team driver, the customer sees who it is (name only for now) while the order is active or finished. */
export const OrderDriver = ({ order }: { order: OrderView }) => {
  const t = useT();
  const apis = useApis();
  const [name, setName] = useState<string | null | undefined>(undefined); // undefined = loading, null = no driver or no name
  const assigned = order.assignedDriverId !== null && order.status !== 'requested' && order.status !== 'cancelled';
  useEffect(() => {
    if (!apis || !assigned) { setName(undefined); return; }
    void apis.orders.people(order.id).then((r) => setName(r.ok && r.data.driver ? r.data.driver.name : undefined));
  }, [apis, order.id, order.status, order.assignedDriverId, assigned]);
  if (!assigned || name === undefined) return null;
  return <Card><Text style={{ ...nativeText.h3 }}>{name !== null && name.trim() !== '' ? t('c.order.driver', { name }) : t('c.order.driverNoName')}</Text></Card>;
};
