import { useEffect, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes } from '@lelelolo/tokens';
import { Card, RateCustomerCard } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/** Shown on a finished order: the shop's private rating of the customer, once per order. */
export const RateCustomer = ({ orderId }: { orderId: string }) => {
  const t = useT();
  const apis = useApis();
  const [rated, setRated] = useState<boolean | null>(null);
  const [rating, setRating] = useState(0);
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.reviews.customerRated(orderId).then((r) => { if (alive && r.ok) setRated(r.data); });
    return () => { alive = false; };
  }, [apis, orderId]);

  const save = async () => {
    if (!apis || busy) return;
    setBusy(true); setError(null);
    const r = await apis.reviews.rateCustomer(orderId, rating, note);
    setBusy(false);
    if (r.ok) setRated(true); else setError(r.message);
  };

  if (rated === null) return null;
  if (rated) return <Card><Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('rate.done')}</Text></Card>;
  return <RateCustomerCard rating={rating} note={note} onRating={setRating} onNote={setNote} onSubmit={() => { void save(); }} busy={busy} error={error} />;
};
