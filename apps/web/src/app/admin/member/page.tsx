'use client';
import { useEffect, useState } from 'react';
import { Shell } from '../../../components/Shell';
import { TranslationEditor, saveExtraTexts } from '../../../components/TranslationEditor';
import { tooLongProblem, type Texts } from '../../../lib/translationTexts';
import { Area, Button, Card, Field, Muted, Notice, Row, Switch } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Tier = { id: string; from_level: number; name_en: string; benefits_en: string };
type Settings = { star_rank_enabled: boolean; star_rank_min_ratings: number };

/** The Master's member tiers: names, the Level each tier starts at, the benefits text, and the Star rank switch. */
export default function MemberTiers() {
  const client = getClient();
  const tiers = useLoad<Tier[]>(async () => (client ? client.from('member_tiers').select('id, from_level, name_en, benefits_en').order('from_level') : { data: null, error: { message: 'not connected' } }));
  const settings = useLoad<Settings>(async () => (client ? client.from('member_settings').select('star_rank_enabled, star_rank_min_ratings').single() : { data: null, error: { message: 'not connected' } }));
  const [rows, setRows] = useState<Tier[]>([]);
  const [on, setOn] = useState(true);
  const [min, setMin] = useState('5');
  const { busy, message, run } = useAction();
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => { if (tiers.data) setRows(tiers.data); }, [tiers.data]);
  useEffect(() => { if (settings.data) { setOn(settings.data.star_rank_enabled); setMin(String(settings.data.star_rank_min_ratings)); } }, [settings.data]);
  const edit = (level: number, patch: Partial<Tier>) => setRows(rows.map((r) => (r.from_level === level ? { ...r, ...patch } : r)));
  /** English goes into the tier itself (the only required text); every other language, Thai included, is written as a translation afterwards. */
  const save = async (r: Tier, texts: Texts): Promise<void> => {
    if (!client) return;
    const tooLong = tooLongProblem(texts, (f) => (f === 'title' ? 30 : 600));
    if (r.name_en.trim() === '') { setProblem('Write the name in English.'); return; }
    if (tooLong) { setProblem(tooLong); return; }
    setProblem(null);
    const ok = await run(async () => client.from('member_tiers').update({ name_en: r.name_en.trim(), benefits_en: r.benefits_en }).eq('from_level', r.from_level), `${r.name_en} saved`, tiers.reload);
    if (!ok) return;
    const extra = await saveExtraTexts('tier', r.id, texts);
    if (extra) setProblem(extra);
  };
  const saveSettings = () => { if (client) void run(async () => client.rpc('set_member_settings', { p_enabled: on, p_min: Number(min) }), 'Star rank saved', settings.reload); };

  return (
    <Shell area="master" title="Member tiers">
      <Card title="Star rank">
        <Muted>The Star rank is the average of the stars vendors gave a customer after finished jobs. A customer sees only their own average, never who rated them or any single rating, and only after the number of ratings below. Switch it off to hide it for everyone.</Muted>
        {settings.error ? <Notice kind="error">{settings.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        {problem ? <Notice kind="error">{problem}</Notice> : null}
        <Switch label="Show Star rank to customers" value={on} onChange={setOn} disabled={busy} />
        <Row>
          <Field kind="integer" label="Ratings needed before it shows" value={min} onChange={(x) => setMin(x.replace(/[^0-9]/g, ''))} inputMode="numeric" maxLength={3} />
          <Button label="Save Star rank" onClick={saveSettings} disabled={busy || !client} />
        </Row>
      </Card>
      {rows.map((r) => <TierCard key={r.from_level} tier={r} busy={busy} onEdit={(patch) => edit(r.from_level, patch)} onSave={(texts) => { void save(r, texts); }} />)}
      <Muted>The benefits text is shown on the customer's Member's benefits page. It is a description only: nothing here changes prices or rewards by itself.</Muted>
    </Shell>
  );
}

/** One tier: English in two boxes, every other language (Thai included) in the shared language editor. Only English is required. */
const TierCard = ({ tier, busy, onEdit, onSave }: { tier: Tier; busy: boolean; onEdit: (patch: Partial<Tier>) => void; onSave: (texts: Texts) => void }) => {
  const [texts, setTexts] = useState<Texts>({});
  return (
    <Card title={`From Level ${tier.from_level}`}>
      <Field label="Name in English" value={tier.name_en} onChange={(x) => onEdit({ name_en: x })} maxLength={30} />
      <Area label="Benefits in English" value={tier.benefits_en} onChange={(x) => onEdit({ benefits_en: x })} maxLength={600} rows={3} />
      <TranslationEditor franchiseId={null} entity="tier" itemId={tier.id} english={{ title: tier.name_en, body: tier.benefits_en }} texts={texts} onTexts={setTexts} disabled={busy}
        labels={{ title: 'Name', body: 'Benefits (optional)' }} hint="Other languages. Choose a language, then write the name and the benefits in it. Every language is optional." />
      <Row><Button label={`Save ${tier.name_en}`} onClick={() => onSave(texts)} disabled={busy || tier.name_en.trim() === ''} /></Row>
    </Card>
  );
};
