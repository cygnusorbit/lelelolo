"""Patch 230: Countries (migration 0067): Admin Countries page, country theme in the colour editor, promos aimed at a country."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("230_countries")
A = "apps/web/src/components/AppearanceEditor.tsx"
p.replace_once(A, "export const AppearanceEditor = ({ franchiseId, scopeLabel }: { franchiseId: string | null; scopeLabel: string }) => {", "export const AppearanceEditor = ({ franchiseId, scopeLabel, countryId = null }: { franchiseId: string | null; scopeLabel: string; countryId?: string | null }) => {")
p.replace_once(A, "  const stored = useLoad<Row7[]>(async () => (client ? client.rpc('get_appearance', { p_franchise: franchiseId }) : { data: null, error: { message: 'not connected' } }), true, franchiseId);",
"""  const stored = useLoad<Row7[]>(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    if (countryId) {
      // A country's own colours; with none yet, start from the platform colours (shown as "inherited").
      const own = await client.from('country_appearance').select('primary_color, primary_text, background, surface, border, text_color, text_muted').eq('country_id', countryId);
      if (own.error) return { data: null, error: own.error };
      if (own.data.length > 0) return { data: own.data.map((r) => ({ ...r, scope_franchise: countryId })), error: null };
    }
    return client.rpc('get_appearance', { p_franchise: franchiseId });
  }, true, `${franchiseId}|${countryId}`);""")
p.replace_once(A, "  const inherited = franchiseId !== null && row !== null && row.scope_franchise === null;", "  const inherited = (franchiseId !== null || countryId !== null) && row !== null && row.scope_franchise === null;")
p.replace_once(A, "  const save = () => run(async () => (client && parsed ? client.rpc('set_appearance', {\n    p_franchise: franchiseId, p_primary:", "  const save = () => run(async () => (client && parsed ? client.rpc(countryId ? 'set_country_appearance' : 'set_appearance', {\n    ...(countryId ? { p_country: countryId } : { p_franchise: franchiseId }), p_primary:")
p.replace_once(A, "    void run(async () => (client ? client.rpc('reset_appearance', { p_franchise: franchiseId }) : { error: { message: 'not connected' } }), 'Colours reset.', stored.reload);", "    void run(async () => (client ? (countryId ? client.rpc('reset_country_appearance', { p_country: countryId }) : client.rpc('reset_appearance', { p_franchise: franchiseId })) : { error: { message: 'not connected' } }), 'Colours reset.', stored.reload);")
p.replace_once(A, "const what = franchiseId === null ? 'Put back the default colours for everyone?'", "const what = countryId ? `Remove ${scopeLabel}'s own colours? Its territories will use the platform colours.` : franchiseId === null ? 'Put back the default colours for everyone?'")
p.replace_once(A, "{inherited ? <Notice kind=\"info\">This franchise uses the platform colours now. Saving gives it its own.</Notice> : null}", "{inherited ? <Notice kind=\"info\">{countryId ? 'This country uses the platform colours now. Saving gives it its own theme.' : 'This franchise uses the platform colours now. Saving gives it its own.'}</Notice> : null}")
p.replace_once(A, "label={franchiseId === null ? 'Back to default colours' : 'Use platform colours'} variant=\"secondary\" disabled={busy || (franchiseId !== null && inherited)}", "label={franchiseId === null && !countryId ? 'Back to default colours' : 'Use platform colours'} variant=\"secondary\" disabled={busy || ((franchiseId !== null || countryId !== null) && inherited)}")
p.replace_once("apps/web/src/lib/nav.ts", "  { href: '/admin/appearance', label: 'Appearance', area: 'master', group: 'Look and feel' },", "  { href: '/admin/appearance', label: 'Appearance', area: 'master', group: 'Look and feel' },\n  { href: '/admin/countries', label: 'Countries', area: 'master', group: 'Look and feel' },")
# promos aimed at a country
E = "apps/web/src/components/PromoEditor.tsx"
p.replace_once(E, "export const PromoEditor = ({ franchiseId, scopeLabel }: { franchiseId: string | null; scopeLabel: string }) => {", "export const PromoEditor = ({ franchiseId, scopeLabel, countryId = null }: { franchiseId: string | null; scopeLabel: string; countryId?: string | null }) => {")
p.replace_once(E, "category_id, starts_at, ends_at, sort_order, active, picture_en_path, picture_th_path, placement').order('sort_order').order('created_at');\n    return franchiseId === null ? q.is('franchise_id', null) : q.eq('franchise_id', franchiseId);\n  }, true, franchiseId);", "category_id, starts_at, ends_at, sort_order, active, picture_en_path, picture_th_path, placement').order('sort_order').order('created_at');\n    if (franchiseId !== null) return q.eq('franchise_id', franchiseId);\n    return countryId === null ? q.is('franchise_id', null).is('country_id', null) : q.is('franchise_id', null).eq('country_id', countryId);\n  }, true, `${franchiseId}|${countryId}`);")
p.replace_once(E, "    const ok = await run(async () => (id ? client.rpc('set_promo_placement', { p_promo: id, p_placement: draft.placement }) : { error: { message: 'The promo could not be saved.' } }), 'Promo saved.', promos.reload);", "    const ok = await run(async () => {\n      if (!id) return { error: { message: 'The promo could not be saved.' } };\n      const placed = await client.rpc('set_promo_placement', { p_promo: id, p_placement: draft.placement });\n      if (placed.error || franchiseId !== null) return placed;\n      return client.rpc('set_promo_country', { p_promo: id, p_country: countryId });\n    }, 'Promo saved.', promos.reload);")
P = "apps/web/src/app/admin/promos/page.tsx"
p.replace_once(P, "  const [scope, setScope] = useState('');\n  const label = scope === '' ? 'everyone' : (franchises.data ?? []).find((f) => f.id === scope)?.name ?? '';", "  const countries = useLoad<Franchise[]>(async () => (client ? client.from('countries').select('id, name:name_en').order('name_en') : { data: null, error: { message: 'not connected' } }));\n  const [scope, setScope] = useState('');\n  // Scope values: '' everyone, 'c:<country id>' one country, otherwise a franchise id.\n  const isCountry = scope.startsWith('c:');\n  const label = scope === '' ? 'everyone' : isCountry ? `customers in ${(countries.data ?? []).find((c) => `c:${c.id}` === scope)?.name ?? ''}` : (franchises.data ?? []).find((f) => f.id === scope)?.name ?? '';")
p.replace_once(P, "options={[{ value: '', label: 'Everyone' }, ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />\n      <PromoEditor franchiseId={scope === '' ? null : scope} scopeLabel={label} />", "options={[{ value: '', label: 'Everyone' }, ...(countries.data ?? []).map((c) => ({ value: `c:${c.id}`, label: `Country: ${c.name}` })), ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />\n      <PromoEditor franchiseId={scope === '' || isCountry ? null : scope} countryId={isCountry ? scope.slice(2) : null} scopeLabel={label} />")
p.create("apps/web/src/app/admin/countries/page.tsx", """'use client';
import { useState } from 'react';
import { Shell } from '../../../components/Shell';
import { AppearanceEditor } from '../../../components/AppearanceEditor';
import { Button, Card, Field, Muted, Notice, Row, Select, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Country = { id: string; code: string; name_en: string; name_th: string; currency: string; default_language: 'en' | 'th' };
type Territory = { id: string; name: string; country_id: string | null };
const LANGUAGES = [{ value: 'en', label: 'English' }, { value: 'th', label: 'Thai' }];

/** Master: the countries, each territory's country, and each country's colour theme. Currency and default language are stored for later; prices and the apps' language do not follow them yet. */
export default function AdminCountries() {
  const client = getClient();
  const none = { data: null, error: { message: 'not connected' } };
  const countries = useLoad<Country[]>(async () => (client ? client.from('countries').select('id, code, name_en, name_th, currency, default_language').order('name_en') : none));
  const territories = useLoad<Territory[]>(async () => (client ? client.from('franchises').select('id, name, country_id').eq('is_master', false).order('name') : none));
  const { busy, message, run } = useAction();
  const [draft, setDraft] = useState({ code: '', nameEn: '', nameTh: '', currency: 'THB', language: 'en' });
  const [themeFor, setThemeFor] = useState('');
  const list = countries.data ?? [];
  const theme = list.find((c) => c.id === (themeFor || list[0]?.id));
  const refresh = async () => { await Promise.all([countries.reload(), territories.reload()]); };
  const valid = /^[A-Za-z]{2}$/.test(draft.code) && draft.nameEn.trim() !== '' && draft.nameTh.trim() !== '' && /^[A-Za-z]{3}$/.test(draft.currency);

  const add = async () => {
    if (!client || !valid) return;
    const ok = await run(async () => client.from('countries').insert({ code: draft.code.toUpperCase(), name_en: draft.nameEn.trim(), name_th: draft.nameTh.trim(), currency: draft.currency.toUpperCase(), default_language: draft.language }), 'Country added', refresh);
    if (ok) setDraft({ code: '', nameEn: '', nameTh: '', currency: 'THB', language: 'en' });
  };
  const assign = (territory: string, country: string) => { if (client) void run(async () => client.from('franchises').update({ country_id: country || null }).eq('id', territory), 'Territory saved', refresh); };
  const remove = (c: Country) => {
    if (!client || !window.confirm(`Delete ${c.name_en}? Its territories go back to the platform colours and its promos are deleted.`)) return;
    void run(async () => client.from('countries').delete().eq('id', c.id), 'Country deleted', refresh);
  };

  return (
    <Shell area="master" title="Countries">
      <Card title="Countries">
        <Muted>Each territory belongs to a country. A country has its own colour theme (below) and can have its own promos (website: Promos). Currency and default language are stored for later: prices still use baht and the apps still follow the phone's language.</Muted>
        {countries.error ? <Notice kind="error">{countries.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Table head={['Code', 'Name (English / Thai)', 'Currency', 'Default language', '']} empty="No countries yet." loading={countries.loading}
          rows={list.map((c) => [c.code, `${c.name_en} / ${c.name_th}`, c.currency, c.default_language === 'th' ? 'Thai' : 'English', <Button key={c.id} label="Delete" variant="secondary" onClick={() => remove(c)} disabled={busy} />])} />
        <Row>
          <Field label="Code (2 letters)" value={draft.code} onChange={(v) => setDraft({ ...draft, code: v })} maxLength={2} />
          <Field label="Name (English)" value={draft.nameEn} onChange={(v) => setDraft({ ...draft, nameEn: v })} maxLength={60} />
          <Field label="Name (Thai)" value={draft.nameTh} onChange={(v) => setDraft({ ...draft, nameTh: v })} maxLength={60} />
          <Field label="Currency (3 letters)" value={draft.currency} onChange={(v) => setDraft({ ...draft, currency: v })} maxLength={3} />
          <Select label="Default language" value={draft.language} onChange={(v) => setDraft({ ...draft, language: v })} options={LANGUAGES} />
          <Button label="Add country" onClick={() => { void add(); }} disabled={busy || !valid} />
        </Row>
      </Card>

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
""")
p.apply()
