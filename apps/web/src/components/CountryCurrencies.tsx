'use client';
import { useEffect, useState } from 'react';
import { currencyName } from '@lelelolo/types';
import { Button, Card, Muted, Notice, Row, Select, Switch } from './ui';
import { CURRENCIES } from '../lib/browserLists';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';

type CountryRef = { id: string; name_en: string; currency: string };

/** Currencies offered: which currencies the franchises and vendors of a Country may use. The Country's own currency is always offered. */
export const CountryCurrencies = ({ countries, version }: { countries: readonly CountryRef[]; version: string }) => {
  const client = getClient();
  const [countryId, setCountryId] = useState('');
  const [chosen, setChosen] = useState<readonly string[]>([]);
  const [listed, setListed] = useState<readonly string[]>([]);
  const offered = useLoad<{ currency: string }[]>(async () => (client && countryId !== '' ? client.from('country_currencies').select('currency').eq('country_id', countryId).order('position') : { data: [], error: null }), true, `${countryId}|${version}`);
  const { busy, message, run } = useAction();
  const country = countries.find((c) => c.id === countryId) ?? null;
  useEffect(() => { const codes = (offered.data ?? []).map((o) => o.currency); setChosen(codes); setListed(codes); }, [offered.data]);

  const add = (code: string) => { if (code === '') return; setListed((l) => (l.includes(code) ? l : [...l, code])); setChosen((c) => (c.includes(code) ? c : [...c, code])); };
  const toggle = (code: string, on: boolean) => setChosen((cur) => (on ? [...cur, code] : cur.filter((c) => c !== code)));
  const codes = listed.filter((c) => chosen.includes(c) || c === country?.currency);
  const save = () => {
    if (!client || !country) return;
    void run(async () => client.rpc('set_country_currencies', { p_country: country.id, p_codes: codes }), 'Currencies saved.', offered.reload);
  };

  return (
    <Card title="Currencies offered">
      <Muted>Choose a country, then add the currencies its franchises and vendors may use. A currency a shop still uses cannot be taken away.</Muted>
      {offered.error ? <Notice kind="error">{offered.error}</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <Select label="Country" value={countryId} onChange={setCountryId} options={[{ value: '', label: 'Choose' }, ...countries.map((c) => ({ value: c.id, label: c.name_en }))]} />
      {country ? (
        <>
          {listed.map((c) => <Switch key={c} label={`${currencyName(c)}${c === country.currency ? ' · default currency' : ''}`} value={chosen.includes(c) || c === country.currency} onChange={(v) => toggle(c, v)} disabled={c === country.currency} />)}
          <Row>
            <Select label="Add a currency" value="" onChange={add} options={[{ value: '', label: 'Choose' }, ...CURRENCIES.filter((c) => !listed.includes(c)).map((c) => ({ value: c, label: currencyName(c) }))]} />
            <Button label={busy ? 'Saving…' : 'Save currencies'} onClick={save} disabled={busy || codes.length === 0} />
          </Row>
        </>
      ) : null}
    </Card>
  );
};
