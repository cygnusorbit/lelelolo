"""Patch 281: Translations step 3c. Master Languages page, Languages offered card on Country settings, Country settings reads the languages table. Migration 0082 is already written and applied."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("281_languages_screens")
W = "apps/web/src"
p.create(W + "/components/LanguagesManager.tsx", r"""'use client';
import { useState } from 'react';
import { Button, Card, Field, Muted, Notice, Row, Switch, Table } from './ui';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';

type Language = { code: string; name_en: string; native_name: string; right_to_left: boolean; active: boolean; position: number };
type Draft = { isNew: boolean; code: string; nameEn: string; nativeName: string; rightToLeft: boolean; active: boolean; position: string };

const CODE = /^[a-z]{2,3}(-[A-Za-z0-9]{2,8})?$/;
/** The database checks the same: an order from 0 to 9999. */
const positionOk = (text: string) => /^\d+$/.test(text) && Number(text) <= 9999;
const draftProblem = (d: Draft): string | null => {
  if (!CODE.test(d.code.trim())) return 'The code looks like en, th or zh-Hant.';
  if (d.nameEn.trim() === '' || d.nativeName.trim() === '') return 'Write the name in English and in the language itself.';
  if (!positionOk(d.position.trim())) return 'Order is a whole number from 0 to 9999.';
  return null;
};

/** Master: the languages the platform can use. A language added here becomes a chip in the Promos and Notices editors once a Country offers it (Country settings, Languages offered). */
export const LanguagesManager = () => {
  const client = getClient();
  const languages = useLoad<Language[]>(async () => (client ? client.from('languages').select('code, name_en, native_name, right_to_left, active, position').order('position') : { data: null, error: { message: 'not connected' } }));
  const { busy, message, run } = useAction();
  const [draft, setDraft] = useState<Draft | null>(null);
  const list = languages.data ?? [];
  const nextPosition = String(list.reduce((m, l) => Math.max(m, l.position), 0) + 10);
  const problem = draft ? draftProblem(draft) : null;
  const set = (patch: Partial<Draft>) => setDraft((d) => (d ? { ...d, ...patch } : d));
  const save = async () => {
    if (!client || !draft || problem) return;
    const ok = await run(async () => client.rpc('set_language', { p_code: draft.code.trim(), p_name_en: draft.nameEn.trim(), p_native_name: draft.nativeName.trim(), p_right_to_left: draft.rightToLeft, p_active: draft.active, p_position: Number(draft.position.trim()) }), 'Language saved.', languages.reload);
    if (ok) setDraft(null);
  };
  const edit = (l: Language) => setDraft({ isNew: false, code: l.code, nameEn: l.name_en, nativeName: l.native_name, rightToLeft: l.right_to_left, active: l.active, position: String(l.position) });

  return (
    <>
      <Card title="Languages">
        <Muted>The languages the platform can use. English is the base text of everything. Switch a language on to let Countries offer it; a language a Country still offers cannot be switched off. Screens are not mirrored for right-to-left languages yet.</Muted>
        {languages.error ? <Notice kind="error">{languages.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Table head={['Order', 'Code', 'Name (English)', 'Name in the language', 'Right to left', 'Switched on', '']} loading={languages.loading} empty="No languages yet."
          rows={list.map((l) => [String(l.position), l.code, l.name_en, l.native_name, l.right_to_left ? 'Yes' : 'No', l.active ? 'Yes' : 'No', <Button key={l.code} label="Edit" variant="secondary" onClick={() => edit(l)} disabled={busy} />])} />
        {draft === null ? <Row><Button label="Add a language" onClick={() => setDraft({ isNew: true, code: '', nameEn: '', nativeName: '', rightToLeft: false, active: true, position: nextPosition })} /></Row> : null}
      </Card>
      {draft ? (
        <Card title={draft.isNew ? 'New language' : `Change ${draft.nameEn}`}>
          <Row>
            {draft.isNew ? <Field label="Code (for example vi)" value={draft.code} onChange={(v) => set({ code: v })} maxLength={12} /> : <Muted>{`Code: ${draft.code}`}</Muted>}
            <Field label="Name (English)" value={draft.nameEn} onChange={(v) => set({ nameEn: v })} maxLength={60} />
            <Field label="Name in the language" value={draft.nativeName} onChange={(v) => set({ nativeName: v })} maxLength={60} />
            <Field label="Order (lower shows first)" kind="integer" value={draft.position} onChange={(v) => set({ position: v })} maxLength={4} />
          </Row>
          <Row>
            <Switch label="Written right to left" value={draft.rightToLeft} onChange={(v) => set({ rightToLeft: v })} />
            <Switch label="Switched on" value={draft.active} onChange={(v) => set({ active: v })} />
          </Row>
          {problem ? <Notice kind="error">{problem}</Notice> : null}
          <Row><Button label={busy ? 'Saving…' : 'Save language'} onClick={() => { void save(); }} disabled={busy || problem !== null} /><Button label="Cancel" variant="secondary" onClick={() => setDraft(null)} /></Row>
        </Card>
      ) : null}
    </>
  );
};
""")
p.create(W + "/components/CountryLanguages.tsx", r"""'use client';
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
""")
p.create(W + "/app/admin/languages/page.tsx", r"""'use client';
import { LanguagesManager } from '../../../components/LanguagesManager';
import { Shell } from '../../../components/Shell';

/** Master: add a language, switch it on or off, set its order. Which Country offers it is set on Country settings. */
export default function AdminLanguages() {
  return (
    <Shell area="master" title="Languages">
      <LanguagesManager />
    </Shell>
  );
}
""")
p.replace_once(W + "/lib/nav.ts", "  { href: '/admin/countries', label: 'Country settings', area: 'master', group: 'Look and feel' },\n", "  { href: '/admin/countries', label: 'Country settings', area: 'master', group: 'Look and feel' },\n  { href: '/admin/languages', label: 'Languages', area: 'master', group: 'Look and feel' },\n")
C = W + "/app/admin/countries/page.tsx"
p.replace_once(C, "default_language: 'en' | 'th';", "default_language: string;")
p.replace_once(C, "const LANGUAGES = [{ value: 'en', label: 'English' }, { value: 'th', label: 'Thai' }];\n", "")
p.replace_n(C, "options={LANGUAGES}", "options={languageOptions}", 2)
p.replace_once(C, "import { AppearanceEditor } from '../../../components/AppearanceEditor';", "import { AppearanceEditor } from '../../../components/AppearanceEditor';\nimport { CountryLanguages } from '../../../components/CountryLanguages';")
p.replace_once(C, "  const { busy, message, run } = useAction();\n", "  const { busy, message, run } = useAction();\n  const languages = useLoad<{ code: string; name_en: string }[]>(async () => (client ? client.from('languages').select('code, name_en').eq('active', true).order('position') : none));\n  const languageOptions = (languages.data ?? []).map((l) => ({ value: l.code, label: l.name_en }));\n  const languageName = (code: string) => (languages.data ?? []).find((l) => l.code === code)?.name_en ?? code;\n")
p.replace_once(C, "c.default_language === 'th' ? 'Thai' : 'English'", "languageName(c.default_language)")
p.replace_once(C, "      <Card title=\"Territories\">", "      {list.length > 0 ? <CountryLanguages countries={list} version={list.map((c) => c.default_language).join(',')} /> : null}\n\n      <Card title=\"Territories\">")
p.replace_once("docs/MASTER_PLAN.md", "| **Languages**, **Translations**, **Translate all** | Website editors for Promos and Notices:", "| **Languages** (also the Master page), **Languages offered** (Country settings card), **Translations**, **Translate all** | Master page Languages (add a language, switch it on or off, set its order); Country settings card Languages offered (which languages a Country's items may use); and the website editors for Promos and Notices:")
p.replace_once("docs/STATUS.md", "- Translations, step 3b of 5, the editor", "- Translations, step 3c of 5 (2026-12-18, patch 281, migration 0082 on TEST): Master page Languages (add a language, switch on or off, order, right-to-left flag) and a Languages offered card on Country settings; the Default language lists now come from the languages table. Fixed a bug: a Country added on the website had no languages, so the editors showed none; a trigger now gives a new Country its default language and English, and adds a changed default. Not seen in a browser yet.\n- Translations, step 3b of 5, the editor")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-18  Languages (step 3c of 5): Master page Languages, a Languages offered card on Country settings, Default language lists read the languages table; a new Country now starts with its default language and English.\n")
p.apply()
