'use client';
import { useEffect, useState } from 'react';
import { MAX_DISCLAIMER, MAX_DOCUMENTS_PER_CATEGORY, PRIVACY_LEVELS, parseDocumentList, type PrivacyLevel } from '@lelelolo/types';
import { Shell } from '../../../components/Shell';
import { Area, Button, Card, Field, H2, Muted, Notice, Row, Select, Switch, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Category = { id: string; group_name: string; name: string; instant_request: boolean; active: boolean; required_documents: string[]; disclaimer_en: string | null; disclaimer_th: string | null; privacy_level: PrivacyLevel };

export default function Categories() {
  const client = getClient();
  const { data, error, loading, reload } = useLoad<Category[]>(async () => (client ? client.from('categories').select('id, group_name, name, instant_request, active, required_documents, disclaimer_en, disclaimer_th, privacy_level').order('group_name').order('name') : { data: null, error: { message: 'not connected' } }));
  const [group, setGroup] = useState('');
  const [name, setName] = useState('');
  const { busy, message, run } = useAction();
  const [pick, setPick] = useState('');
  const [docs, setDocs] = useState('');
  const [en, setEn] = useState('');
  const [th, setTh] = useState('');
  const [privacy, setPrivacy] = useState<PrivacyLevel>('standard');
  const [problem, setProblem] = useState<string | null>(null);
  const chosen = (data ?? []).find((c) => c.id === pick) ?? null;
  useEffect(() => {
    setDocs((chosen?.required_documents ?? []).join('\n')); setEn(chosen?.disclaimer_en ?? ''); setTh(chosen?.disclaimer_th ?? ''); setPrivacy(chosen?.privacy_level ?? 'standard'); setProblem(null);
  }, [chosen?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  const saveRules = async () => {
    if (!client || !chosen) return;
    const list = parseDocumentList(docs);
    if (!list.ok) { setProblem(list.problem === 'count' ? `A category can ask for ${MAX_DOCUMENTS_PER_CATEGORY} documents at most.` : 'Each document name needs 2 to 60 characters.'); return; }
    setProblem(null);
    await run(async () => client.rpc('set_category_requirements', { p_category: chosen.id, p_documents: list.names, p_disclaimer_en: en.trim() || null, p_disclaimer_th: th.trim() || null, p_privacy: privacy }), 'Verification rules saved', reload);
  };

  const add = async () => {
    if (!client) return;
    const ok = await run(async () => client.from('categories').insert({ group_name: group.trim(), name: name.trim() }), 'Category added', reload);
    if (ok) setName('');
  };
  const patch = (id: string, change: Partial<Pick<Category, 'instant_request' | 'active'>>) =>
    run(async () => (client ? client.from('categories').update(change).eq('id', id) : { error: { message: 'not connected' } }), 'Saved', reload);

  return (
    <Shell area="master" title="Categories">
      <Card>
        <H2>Service categories</H2>
        <Muted>"Request now" lets customers ask for this service and get offers within minutes. Turn it on only for urgent services such as plumbing or electrical. Hiding a category hides it from new shops and search.</Muted>
        {error ? <Notice kind="error">{error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Table
          head={['Group', 'Category', 'Request now', 'Visible']}
          empty="No categories yet."
          loading={loading}
          rows={(data ?? []).map((c) => [
            c.group_name, c.name,
            <Switch key={`i${c.id}`} label={c.instant_request ? 'On' : 'Off'} value={c.instant_request} disabled={busy} onChange={(v) => { void patch(c.id, { instant_request: v }); }} />,
            <Switch key={`a${c.id}`} label={c.active ? 'Shown' : 'Hidden'} value={c.active} disabled={busy} onChange={(v) => { void patch(c.id, { active: v }); }} />,
          ])}
        />
        <Row>
          <Field label="Group" value={group} onChange={setGroup} placeholder="Home services" maxLength={60} />
          <Field label="Category name" value={name} onChange={setName} placeholder="Plumbing" maxLength={60} />
          <Button label="Add category" onClick={() => { void add(); }} disabled={busy || group.trim() === '' || name.trim() === ''} />
        </Row>
      </Card>

      <Card>
        <H2>Verification rules</H2>
        <Muted>Choose the documents a provider in this category must send (for example a licence). Franchise staff check each one. When every document is approved the shop shows a Verified badge. Leave the list empty if no proof is needed. The disclaimer is shown to customers on the shop page. A private category hides the shop description and address from the public web page.</Muted>
        <Select label="Category" value={pick} onChange={setPick} options={[{ value: '', label: 'Choose a category' }, ...(data ?? []).map((c) => ({ value: c.id, label: `${c.group_name} · ${c.name}` }))]} />
        {chosen ? (
          <>
            <Area label="Required documents (one per line)" value={docs} onChange={setDocs} placeholder={'Professional licence\nInsurance certificate'} />
            <Row>
              <Area label="Disclaimer in English" value={en} onChange={setEn} maxLength={MAX_DISCLAIMER} rows={3} />
              <Area label="Disclaimer in Thai" value={th} onChange={setTh} maxLength={MAX_DISCLAIMER} rows={3} />
            </Row>
            <Select label="Privacy" value={privacy} onChange={(v) => setPrivacy(PRIVACY_LEVELS.find((l) => l === v) ?? 'standard')} options={[{ value: 'standard', label: 'Standard' }, { value: 'private', label: 'Private (hide description and address on the web)' }]} />
            {problem ? <Notice kind="error">{problem}</Notice> : null}
            <Row><Button label="Save verification rules" onClick={() => { void saveRules(); }} disabled={busy} /></Row>
          </>
        ) : null}
      </Card>
    </Shell>
  );
}
