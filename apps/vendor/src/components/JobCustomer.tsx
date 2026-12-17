import { useEffect, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { Card } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/** Driver mode: the customer's name on an assigned job (no phone number: the chat and the phone stay with the vendor). */
export const JobCustomer = ({ orderId }: { orderId: string }) => {
  const t = useT();
  const apis = useApis();
  const [name, setName] = useState<string | null>(null);
  useEffect(() => {
    if (!apis) return;
    void apis.orders.people(orderId).then((r) => setName(r.ok ? r.data.customerName : null));
  }, [apis, orderId]);
  if (name === null || name.trim() === '') return null;
  return <Card><Text style={{ ...nativeText.h3 }}>{t('job.customer', { name })}</Text></Card>;
};
