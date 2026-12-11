import { useCallback, useEffect, useRef, useState } from 'react';
import type { PaymentMethodValue } from '@lelelolo/types';
import { useApis, useAuth } from './session';

/**
 * The payment choice on the order and Request now screens. It starts as cash and switches to the person's preferred method
 * (Account -> Payment methods) once that has loaded, unless they already tapped a choice.
 */
export const usePreferredPayment = (): [PaymentMethodValue, (m: PaymentMethodValue) => void] => {
  const apis = useApis();
  const { status } = useAuth();
  const [payment, setPayment] = useState<PaymentMethodValue>('cash');
  const touched = useRef(false);
  useEffect(() => {
    if (!apis || status !== 'signed_in') return undefined;
    let alive = true;
    void apis.account.profile().then((r) => { if (alive && !touched.current && r.ok && r.data.preferredPayment) setPayment(r.data.preferredPayment); });
    return () => { alive = false; };
  }, [apis, status]);
  const choose = useCallback((m: PaymentMethodValue) => { touched.current = true; setPayment(m); }, []);
  return [payment, choose];
};
