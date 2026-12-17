'use client';
import { PaymentMethodSchema, paymentLabel, paymentMethods, type PaymentMethodValue } from '@lelelolo/types';
import { z } from 'zod';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { Card, Muted, Notice, Row, Switch } from './ui';

/**
 * The Master switches each payment method on or off. Customers and vendors see only the methods that are on, and the database refuses the others.
 * At first launch only cash is on. Orders already made keep their method.
 */
export const PaymentMethodsCard = () => {
  const client = getClient();
  const enabled = useLoad(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    const { data, error } = await client.rpc('enabled_payment_methods');
    if (error) return { data: null, error };
    const parsed = z.array(PaymentMethodSchema).safeParse(data);
    return parsed.success ? { data: parsed.data, error: null } : { data: null, error: { message: 'The payment methods could not be read.' } };
  });
  const { busy, message, run } = useAction();

  const set = async (method: PaymentMethodValue, on: boolean) => {
    if (!client) return;
    await run(async () => client.rpc('set_payment_method_enabled', { p_method: method, p_on: on }), 'Saved', enabled.reload);
  };

  const on = enabled.data ?? [];
  return (
    <Card title="Payment methods">
      <Muted>Switch each way of paying on or off. Customers and vendors see only the methods that are on, and the database refuses the others, even from an old app. At least one must stay on. Orders already made keep the method they were made with.</Muted>
      {enabled.error ? <Notice kind="error">{enabled.error}</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      {paymentMethods.map((m) => (
        <Row key={m}><Switch label={`${paymentLabel[m]} (${m})`} value={on.includes(m)} disabled={busy || enabled.loading} onChange={(next) => { void set(m, next); }} /></Row>
      ))}
    </Card>
  );
};
