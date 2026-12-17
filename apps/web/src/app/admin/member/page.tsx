'use client';
import { useEffect, useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Area, Button, Card, Field, Muted, Notice, Row, Switch } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Tier = { from_level: number; name_en: string; name_th: string; benefits_en: string; benefits_th: string };
type Settings = { star_rank_enabled: boolean; star_rank_min_ratings: number };

/** The Master's member tiers: names, the Level each tier starts at, the benefits text, and the Star rank switch. */
export default function MemberTiers() {
  const client = getClient();
  const tiers = useLoad<Tier[]>(async () => (client ? client.from('member_tiers').select('from_level, name_en, name_th, benefits_en, benefits_th').order('from_level') : { data: null, error: { message: 'not connected' } }));
  const settings = useLoad<Settings>(async () => (client ? client.from('member_settings').select('star_rank_enabled, star_rank_min_ratings').single() : { data: null, error: { message: 'not connected' } }));
  const [rows, setRows] = useState<Tier[]>([]);
  const [on, setOn] = useState(true);
  const [min, setMin] = useState('5');
  const { busy, message, run } = useAction();
  useEffect(() => { if (tiers.data) setRows(tiers.data); }, [tiers.data]);
  useEffect(() => { if (settings.data) { setOn(settings.data.star_rank_enabled); setMin(String(settings.data.star_rank_min_ratings)); } }, [settings.data]);
  const edit = (level: number, patch: Partial<Tier>) => setRows(rows.map((r) => (r.from_level === level ? { ...r, ...patch } : r)));
  const save = (r: Tier) => { if (client) void run(async () => client.from('member_tiers').update({ name_en: r.name_en.trim(), name_th: r.name_th.trim(), benefits_en: r.benefits_en, benefits_th: r.benefits_th }).eq('from_level', r.from_level), `${r.name_en} saved`, tiers.reload); };
  const saveSettings = () => { if (client) void run(async () => client.rpc('set_member_settings', { p_enabled: on, p_min: Number(min) }), 'Star rank saved', settings.reload); };

  return (
    <Shell area="master" title="Member tiers">
      <Card title="Star rank">
        <Muted>The Star rank is the average of the stars vendors gave a customer after finished jobs. A customer sees only their own average, never who rated them or any single rating, and only after the number of ratings below. Switch it off to hide it for everyone.</Muted>
        {settings.error ? <Notice kind="error">{settings.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Switch label="Show Star rank to customers" value={on} onChange={setOn} disabled={busy} />
        <Row>
          <Field kind="integer" label="Ratings needed before it shows" value={min} onChange={(x) => setMin(x.replace(/[^0-9]/g, ''))} inputMode="numeric" maxLength={3} />
          <Button label="Save Star rank" onClick={saveSettings} disabled={busy || !client} />
        </Row>
      </Card>
      {rows.map((r) => (
        <Card key={r.from_level} title={`From Level ${r.from_level}`}>
          <Row>
            <Field label="Name in English" value={r.name_en} onChange={(x) => edit(r.from_level, { name_en: x })} maxLength={30} />
            <Field label="Name in Thai" value={r.name_th} onChange={(x) => edit(r.from_level, { name_th: x })} maxLength={30} />
          </Row>
          <Row>
            <Area label="Benefits in English" value={r.benefits_en} onChange={(x) => edit(r.from_level, { benefits_en: x })} maxLength={600} rows={3} />
            <Area label="Benefits in Thai" value={r.benefits_th} onChange={(x) => edit(r.from_level, { benefits_th: x })} maxLength={600} rows={3} />
          </Row>
          <Row><Button label={`Save ${r.name_en}`} onClick={() => save(r)} disabled={busy || r.name_en.trim() === '' || r.name_th.trim() === ''} /></Row>
        </Card>
      ))}
      <Muted>The benefits text is shown on the customer's Member's benefits page. It is a description only: nothing here changes prices or rewards by itself.</Muted>
    </Shell>
  );
}
