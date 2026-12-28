'use client';
import { useEffect, useState } from 'react';
import { Button, Card, Muted, Notice, Row, Select, Switch } from './ui';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';

type Option = { code: string; name_en: string; native_name: string; position: number };
type Offered = { language_code: string; position: number };
type CountryRef = { id: string; name_en: string; default_language: string };

/** Languages offered: which of the active languages a Country's Promos and Notices may be written in. The Country's default language is always offered. */
export const CountryLanguages = ({ countries, version }: { countries: readonly CountryRef[]; version: string }) => {
  const client = getClient();
  const none = { data: null, error: { message: 'not connected' } };
  const languages = useLoad<Option[]>(async () => (client ? client.from('languages').select('code, name_en, native_name, position').eq('active', true).order('position') : none), true, version);
  const [countryId, setCountryId] = useState('');
  const offered = useLoad<Offered[]>(async () => (client && countryId !== '' ? client.from('country_languages').select('language_code, position').eq('country_id', countryId).order('position') : { data: [], error: null }), true, `${countryId}|${version}`);
  const [chosen, setChosen] = useState<readonly string[]>([]);
  const { busy, message, run } = useAction();
  const country = countries.find((c) => c.id === countryId) ?? null;
  const all = languages.data ?? [];
  useEffect(() => { setChosen((offered.data ?? []).map((o) => o.language_code)); }, [offered.data]);

  const toggle = (code: string, on: boolean) => setChosen((cur) => (on ? [...cur, code] : cur.filter((c) => c !== code)));
  // Keeps the order the Country already has; newly switched-on languages follow in the Master's language order.
  const ordered = [...(offered.data ?? []).map((o) => o.language_code).filter((c) => chosen.includes(c)), ...all.map((l) => l.code).filter((c) => chosen.includes(c) && !(offered.data ?? []).some((o) => o.language_code === c))];
  const codes = country && !ordered.includes(country.default_language) ? [country.default_language, ...ordered] : ordered;
  const save = () => {
    if (!client || !country) return;
    void run(async () => client.rpc('set_country_languages', { p_country: country.id, p_codes: codes }), 'Languages saved.', offered.reload);
  };

  return (
    <Card title="Languages offered">
      <Muted>Choose a country, then switch on the languages its Promos and Notices may be written in. Add a new language first on the Languages page.</Muted>
      {languages.error ? <Notice kind="error">{languages.error}</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <Select label="Country" value={countryId} onChange={setCountryId} options={[{ value: '', label: 'Choose' }, ...countries.map((c) => ({ value: c.id, label: c.name_en }))]} />
      {country ? (
        <>
          {all.map((l) => (
            <Switch key={l.code} label={`${l.name_en} (${l.native_name})${l.code === country.default_language ? ' · default language' : ''}`} value={chosen.includes(l.code) || l.code === country.default_language} onChange={(v) => toggle(l.code, v)} disabled={busy || l.code === country.default_language} />
          ))}
          <Row><Button label={busy ? 'Saving…' : 'Save languages'} onClick={save} disabled={busy || codes.length === 0} /></Row>
        </>
      ) : null}
    </Card>
  );
};
