'use client';
import { useState } from 'react';
import { currencyName } from '@lelelolo/types';
import { Button, Card, Field, Muted, Notice, Row, Select, Table } from './ui';
import { CURRENCIES } from '../lib/browserLists';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';

type Rate = { currency: string; per_usd: number | string; updated_at: string };
/** Up to six decimals, above zero (the database checks the same range). */
const rateOk = (text: string): boolean => /^\d+(\.\d{1,6})?$/.test(text.trim()) && Number(text) > 0 && Number(text) <= 10_000_000;

/** Exchange rate: how much of a currency one US dollar is worth. Used to compare shops only, never to charge. */
export const ExchangeRates = () => {
  const client = getClient();
  const rates = useLoad<Rate[]>(async () => (client ? client.from('exchange_rates').select('currency, per_usd, updated_at').order('currency') : { data: null, error: { message: 'not connected' } }));
  const [currency, setCurrency] = useState('');
  const [rate, setRate] = useState('');
  const { busy, message, run } = useAction();
  const save = async (code: string, value: number | null) => {
    if (!client) return;
    const ok = await run(async () => client.rpc('set_exchange_rate', { p_currency: code, p_per_usd: value }), value === null ? 'Exchange rate removed.' : 'Exchange rate saved.', rates.reload);
    if (ok) { setCurrency(''); setRate(''); }
  };
  return (
    <Card title="Exchange rate">
      <Muted>How much one US dollar is worth in each currency. It only compares shops (Lowest price, the price filter and the &quot;about&quot; amount). Customers always pay in the shop&apos;s own currency. Update it yourself when rates move.</Muted>
      {rates.error ? <Notice kind="error">{rates.error}</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <Table head={['Currency', '1 US dollar =', 'Last change', '']} empty="No exchange rates yet." loading={rates.loading}
        rows={(rates.data ?? []).map((r) => [currencyName(r.currency), `${Number(r.per_usd)} ${r.currency}`, new Date(r.updated_at).toLocaleString(),
          r.currency === 'USD' ? '' : <Button key={r.currency} label="Remove" variant="secondary" disabled={busy} onClick={() => { void save(r.currency, null); }} />])} />
      <Row>
        <Select label="Currency" value={currency} onChange={setCurrency} options={[{ value: '', label: 'Choose' }, ...CURRENCIES.filter((c) => c !== 'USD').map((c) => ({ value: c, label: currencyName(c) }))]} />
        <Field label={`1 US dollar = how much${currency ? ` ${currency}` : ''}`} value={rate} onChange={setRate} inputMode="decimal" maxLength={14} />
        <Button label="Save exchange rate" disabled={busy || currency === '' || !rateOk(rate)} onClick={() => { void save(currency, Number(rate)); }} />
      </Row>
    </Card>
  );
};
