import { useEffect, useState } from 'react';
import type { PaymentMethodValue } from '@lelelolo/types';
import { useApis } from './AuthProvider';

/**
 * The payment methods the Master has switched on. Cash until the answer arrives (cash is the only method on at first launch);
 * the database refuses any method that is off, so a wrong guess here can never place an order.
 */
export const useEnabledPaymentMethods = (): readonly PaymentMethodValue[] => {
  const apis = useApis();
  const [methods, setMethods] = useState<readonly PaymentMethodValue[]>(['cash']);
  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void apis.platform.enabledPaymentMethods().then((r) => { if (alive && r.ok && r.data.length > 0) setMethods(r.data); });
    return () => { alive = false; };
  }, [apis]);
  return methods;
};
