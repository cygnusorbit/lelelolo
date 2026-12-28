'use client';
import { useState } from 'react';
import { Shell } from '../../../components/Shell';
import { ItemNames } from '../../../components/ItemNames';
import { AppearanceEditor } from '../../../components/AppearanceEditor';
import { CountryLanguages } from '../../../components/CountryLanguages';
import { Button, Card, Field, Muted, Notice, Row, Select, Switch, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Country = { id: string; code: string; name_en: string; currency: string; default_language: string; time_zone: string; phone_code: string; date_format: 'dmy' | 'mdy' | 'ymd'; distance_unit: 'km' | 'mi'; offer_cards_enabled: boolean; offer_cards_limit: number; road_route_enabled: boolean; road_route_limit: number };
type Territory = { id: string; name: string; country_id: string | null };
const DATE_FORMATS = [{ value: 'dmy', label: 'Day / month / year (31/12/2026)' }, { value: 'mdy', label: 'Month / day / year (12/31/2026)' }, { value: 'ymd', label: 'Year / month / day (2026/12/31)' }];
const DISTANCE_UNITS = [{ value: 'km', label: 'Kilometres' }, { value: 'mi', label: 'Miles' }];
/** The browser's own lists of time zones and currencies; older browsers without them get a short list. */
const browserList = (kind: 'timeZone' | 'currency', fallback: string[]): string[] => {
  const fn = (Intl as unknown as { supportedValuesOf?: (k: string) => string[] }).supportedValuesOf;
  return fn ? fn(kind) : fallback;
};
const TIME_ZONES = Array.from(new Set(['UTC', ...browserList('timeZone', ['Asia/Bangkok'])]));
const CURRENCIES = browserList('currency', ['THB', 'USD', 'EUR', 'JPY', 'VND', 'IDR', 'MYR', 'SGD', 'PHP', 'CNY', 'INR', 'GBP', 'AUD']);
const choose = (all: string[], current: string) => [{ value: '', label: 'Choose' }, ...(current !== '' && !all.includes(current) ? [current, ...all] : all).map((v) => ({ value: v, label: v }))];
const PHONE_CODE = /^\+[0-9]{1,4}$/;
/** The Home row Offer cards shows between 1 and 30 cards (the database checks the same). */
const limitOk = (text: string) => /^\d+$/.test(text) && Number(text) >= 1 && Number(text) <= 30;
/** Road route requests per person per day: 1 to 2000 (the database checks the same). */
const routeLimitOk = (text: string) => /^\d+$/.test(text) && Number(text) >= 1 && Number(text) <= 2000;
const BLANK = { code: '', nameEn: '', currency: '', language: 'en', timeZone: '', phoneCode: '', dateFormat: 'dmy', distanceUnit: 'km' };
type Basics = { currency: string; language: string; timeZone: string; phoneCode: string; dateFormat: string; distanceUnit: string; offerCards: boolean; offerCardsLimit: string; roadRoute: boolean; roadRouteLimit: string };

/** Master: the countries and their basics (currency, language, time zone, phone code, date format, distance unit), each territory's country, and each country's colour theme. The apps do not read the basics yet. */
export default function AdminCountries() {
  const client = getClient();
  const none = { data: null, error: { message: 'not connected' } };
  const countries = useLoad<Country[]>(async () => (client ? client.from('countries').select('id, code, name_en, currency, default_language, time_zone, phone_code, date_format, distance_unit, offer_cards_enabled, offer_cards_limit, road_route_enabled, road_route_limit').order('name_en') : none));
  const territories = useLoad<Territory[]>(async () => (client ? client.from('franchises').select('id, name, country_id').eq('is_master', false).order('name') : none));
  const { busy, message, run } = useAction();
  const languages = useLoad<{ code: string; name_en: string }[]>(async () => (client ? client.from('languages').select('code, name_en').eq('active', true).order('position') : none));
  const languageOptions = (languages.data ?? []).map((l) => ({ value: l.code, label: l.name_en }));
  const languageName = (code: string) => (languages.data ?? []).find((l) => l.code === code)?.name_en ?? code;
  const [draft, setDraft] = useState(BLANK);
  const [editFor, setEditFor] = useState('');
  const [edit, setEdit] = useState<Basics | null>(null);
  const [themeFor, setThemeFor] = useState('');
  const list = countries.data ?? [];
  const theme = list.find((c) => c.id === (themeFor || list[0]?.id));
  const refresh = async () => { await Promise.all([countries.reload(), territories.reload()]); };
  const valid = /^[A-Za-z]{2}$/.test(draft.code) && draft.nameEn.trim() !== '' && draft.currency !== '' && draft.timeZone !== '' && PHONE_CODE.test(draft.phoneCode.trim());
  const pick = (id: string) => {
    setEditFor(id);
    const c = list.find((x) => x.id === id);
    setEdit(c ? { currency: c.currency, language: c.default_language, timeZone: c.time_zone, phoneCode: c.phone_code, dateFormat: c.date_format, distanceUnit: c.distance_unit, offerCards: c.offer_cards_enabled, offerCardsLimit: String(c.offer_cards_limit), roadRoute: c.road_route_enabled, roadRouteLimit: String(c.road_route_limit) } : null);
  };
  const saveBasics = async () => {
    if (!client || !edit || editFor === '' || !PHONE_CODE.test(edit.phoneCode.trim()) || !limitOk(edit.offerCardsLimit) || !routeLimitOk(edit.roadRouteLimit)) return;
    await run(async () => client.from('countries').update({ currency: edit.currency.toUpperCase(), default_language: edit.language, time_zone: edit.timeZone, phone_code: edit.phoneCode.trim(), date_format: edit.dateFormat, distance_unit: edit.distanceUnit, offer_cards_enabled: edit.offerCards, offer_cards_limit: Number(edit.offerCardsLimit), road_route_enabled: edit.roadRoute, road_route_limit: Number(edit.roadRouteLimit) }).eq('id', editFor), 'Country saved', refresh);
  };

  const add = async () => {
    if (!client || !valid) return;
    const ok = await run(async () => client.from('countries').insert({ code: draft.code.toUpperCase(), name_en: draft.nameEn.trim(), currency: draft.currency.toUpperCase(), default_language: draft.language, time_zone: draft.timeZone, phone_code: draft.phoneCode.trim(), date_format: draft.dateFormat, distance_unit: draft.distanceUnit }), 'Country added', refresh);
    if (ok) setDraft(BLANK);
  };
  const assign = (territory: string, country: string) => { if (client) void run(async () => client.from('franchises').update({ country_id: country || null }).eq('id', territory), 'Territory saved', refresh); };
  const remove = (c: Country) => {
    if (!client || !window.confirm(`Delete ${c.name_en}? Its territories go back to the platform colours and its promos are deleted.`)) return;
    void run(async () => client.from('countries').delete().eq('id', c.id), 'Country deleted', refresh);
  };

  return (
    <Shell area="master" title="Country settings">
      <Card title="Country settings">
        <Muted>Each territory belongs to a country. A country has its own colour theme (below) and can have its own promos (website: Promos). A country also holds the basics that prices, dates and labels will read: currency, default language, time zone, phone code, date format and distance unit. The apps do not read the basics yet, so prices still show baht until the next step. A country's currency cannot change once a vendor there has an offer or an order.</Muted>
        {countries.error ? <Notice kind="error">{countries.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Table head={['Code', 'Name (English)', 'Currency', 'Default language', 'Time zone', 'Phone code', 'Date format', 'Distance unit', '']} empty="No countries yet." loading={countries.loading}
          rows={list.map((c) => [c.code, c.name_en, c.currency, languageName(c.default_language), c.time_zone, c.phone_code, c.date_format, c.distance_unit === 'mi' ? 'Miles' : 'Kilometres', <Button key={c.id} label="Delete" variant="secondary" onClick={() => remove(c)} disabled={busy} />])} />
        <Row>
          <Field label="Code (2 letters)" value={draft.code} onChange={(v) => setDraft({ ...draft, code: v })} maxLength={2} />
          <Field label="Name (English)" value={draft.nameEn} onChange={(v) => setDraft({ ...draft, nameEn: v })} maxLength={60} />
          <Select label="Currency" value={draft.currency} onChange={(v) => setDraft({ ...draft, currency: v })} options={choose(CURRENCIES, draft.currency)} />
          <Select label="Default language" value={draft.language} onChange={(v) => setDraft({ ...draft, language: v })} options={languageOptions} />
          <Select label="Time zone" value={draft.timeZone} onChange={(v) => setDraft({ ...draft, timeZone: v })} options={choose(TIME_ZONES, draft.timeZone)} />
          <Field label="Phone code (for example +66)" value={draft.phoneCode} onChange={(v) => setDraft({ ...draft, phoneCode: v })} inputMode="tel" maxLength={5} />
          <Select label="Date format" value={draft.dateFormat} onChange={(v) => setDraft({ ...draft, dateFormat: v })} options={DATE_FORMATS} />
          <Select label="Distance unit" value={draft.distanceUnit} onChange={(v) => setDraft({ ...draft, distanceUnit: v })} options={DISTANCE_UNITS} />
          <Button label="Add country" onClick={() => { void add(); }} disabled={busy || !valid} />
        </Row>
      </Card>

      {list.length > 0 ? (
        <ItemNames entity="country" maxLength={60} title="Country names" pickLabel="Country" pickPlaceholder="Choose a country" saveLabel="Save country names"
          intro="The name of a country in each language. English is the name in the table above. A language with no name shows the English name."
          hint="Choose a language, then write the country name in it. Every language is optional."
          items={list.map((c) => ({ id: c.id, label: `${c.code} · ${c.name_en}`, english: c.name_en }))} onSaved={refresh} />
      ) : null}

      {list.length > 0 ? (
        <Card title="Change a country's basics">
          <Muted>Pick a country, change its basics, then save. The currency is locked while a vendor in that country has an offer or an order.</Muted>
          <Select label="Country" value={editFor} onChange={pick} options={[{ value: '', label: 'Choose' }, ...list.map((c) => ({ value: c.id, label: c.name_en }))]} />
          {edit ? (
            <>
              <Row>
                <Select label="Currency" value={edit.currency} onChange={(v) => setEdit({ ...edit, currency: v })} options={choose(CURRENCIES, edit.currency)} />
                <Select label="Default language" value={edit.language} onChange={(v) => setEdit({ ...edit, language: v })} options={languageOptions} />
                <Select label="Time zone" value={edit.timeZone} onChange={(v) => setEdit({ ...edit, timeZone: v })} options={choose(TIME_ZONES, edit.timeZone)} />
              </Row>
              <Row>
                <Field label="Phone code (for example +66)" value={edit.phoneCode} onChange={(v) => setEdit({ ...edit, phoneCode: v })} inputMode="tel" maxLength={5} />
                <Select label="Date format" value={edit.dateFormat} onChange={(v) => setEdit({ ...edit, dateFormat: v })} options={DATE_FORMATS} />
                <Select label="Distance unit" value={edit.distanceUnit} onChange={(v) => setEdit({ ...edit, distanceUnit: v })} options={DISTANCE_UNITS} />
              </Row>
              <Row>
                <Switch label="Show Offer cards on Home" value={edit.offerCards} onChange={(v) => setEdit({ ...edit, offerCards: v })} />
                <Field label="Offer cards: most cards shown (1 to 30)" kind="integer" value={edit.offerCardsLimit} onChange={(v) => setEdit({ ...edit, offerCardsLimit: v })} maxLength={2} />
                <Switch label="Show road route on order page" value={edit.roadRoute} onChange={(v) => setEdit({ ...edit, roadRoute: v })} />
                <Field label="Road route limit per day (1 to 2000, per person)" kind="integer" value={edit.roadRouteLimit} onChange={(v) => setEdit({ ...edit, roadRouteLimit: v })} maxLength={4} />
              </Row>
              <Row><Button label="Save basics" onClick={() => { void saveBasics(); }} disabled={busy || !PHONE_CODE.test(edit.phoneCode.trim()) || !limitOk(edit.offerCardsLimit) || !routeLimitOk(edit.roadRouteLimit)} /></Row>
            </>
          ) : null}
        </Card>
      ) : null}

      {list.length > 0 ? <CountryLanguages countries={list} version={list.map((c) => c.default_language).join(',')} /> : null}

      <Card title="Territories">
        <Muted>Choose each territory's country. A territory with no country uses the platform colours.</Muted>
        {territories.error ? <Notice kind="error">{territories.error}</Notice> : null}
        <Table head={['Territory', 'Country']} empty="No territories yet." loading={territories.loading}
          rows={(territories.data ?? []).map((t) => [t.name, <Select key={t.id} label={`Country of ${t.name}`} value={t.country_id ?? ''} onChange={(v) => assign(t.id, v)} options={[{ value: '', label: 'No country' }, ...list.map((c) => ({ value: c.id, label: c.name_en }))]} />])} />
      </Card>

      {list.length > 0 ? (
        <>
          <Select label="Country theme for" value={theme?.id ?? ''} onChange={setThemeFor} options={list.map((c) => ({ value: c.id, label: c.name_en }))} />
          {theme ? <AppearanceEditor franchiseId={null} countryId={theme.id} scopeLabel={theme.name_en} /> : null}
        </>
      ) : null}
    </Shell>
  );
}
