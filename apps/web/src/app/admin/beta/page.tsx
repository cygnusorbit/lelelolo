'use client';
import { useEffect, useState } from 'react';
import { BetaProgressSchema, progressText, targetReached } from '@lelelolo/types';
import { Shell } from '../../../components/Shell';
import { Area, Button, Card, Field, Muted, Notice, Row, Switch } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

const numberOrNull = (text: string): number | null | 'bad' => {
  if (text.trim() === '') return null;
  const n = Number(text);
  return Number.isInteger(n) && n >= 0 ? n : 'bad';
};

/** The Master's beta page: is the beta open, when it ends, the targets, the founding reward, and the live numbers against the targets. */
export default function Beta() {
  const client = getClient();
  const progress = useLoad(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    const { data, error } = await client.rpc('beta_progress');
    if (error) return { data: null, error };
    const parsed = BetaProgressSchema.safeParse(data);
    return parsed.success ? { data: parsed.data, error: null } : { data: null, error: { message: 'The beta numbers could not be read.' } };
  });
  const { busy, message, run } = useAction();
  const [open, setOpen] = useState(true);
  const [ends, setEnds] = useState('');
  const [vendors, setVendors] = useState('');
  const [jobs, setJobs] = useState('');
  const [repeat, setRepeat] = useState('');
  const [reward, setReward] = useState('');
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => {
    const p = progress.data;
    if (!p) return;
    setOpen(p.beta_open); setEnds(p.ends_on ?? ''); setReward(p.founding_reward);
    setVendors(p.targets.vendors === null ? '' : String(p.targets.vendors));
    setJobs(p.targets.jobs === null ? '' : String(p.targets.jobs));
    setRepeat(p.targets.repeat === null ? '' : String(p.targets.repeat));
  }, [progress.data]);

  const save = async () => {
    if (!client) return;
    const v = numberOrNull(vendors); const j = numberOrNull(jobs); const r = numberOrNull(repeat);
    if (v === 'bad' || j === 'bad' || r === 'bad') { setProblem('Targets are whole numbers from 0, or empty for no target.'); return; }
    if (ends !== '' && !/^\d{4}-\d{2}-\d{2}$/.test(ends)) { setProblem('Write the end date as year-month-day, for example 2027-03-31, or leave it empty.'); return; }
    setProblem(null);
    await run(async () => client.rpc('set_beta', { p_open: open, p_ends_on: ends === '' ? null : ends, p_vendors: v, p_jobs: j, p_repeat: r, p_reward: reward }), 'Saved', progress.reload);
  };

  const p = progress.data;
  const line = (label: string, value: number, target: number | null) => (
    <Row><strong>{label}</strong><span>{progressText(value, target)}{targetReached(value, target) ? ' (target reached)' : ''}</span></Row>
  );
  return (
    <Shell area="master" title="Beta">
      <Card title="Where the beta stands">
        {progress.error ? <Notice kind="error">{progress.error}</Notice> : null}
        {p ? (
          <>
            <Muted>{p.open_now ? 'The beta is open. New vendors who are approved now become Founding vendors.' : 'The beta is closed. Vendors approved now are not Founding vendors.'}</Muted>
            {line('Live vendors (approved and published)', p.vendors, p.targets.vendors)}
            {line('Finished jobs', p.jobs, p.targets.jobs)}
            {line('Repeat customers (2 or more finished jobs)', p.repeat_customers, p.targets.repeat)}
            {line('Founding vendors', p.founding_vendors, null)}
          </>
        ) : null}
      </Card>
      <Card title="Beta settings">
        <Muted>While the beta is open, the apps and the website show a Beta label and a note that paid plans come later. The end date is the last open day. Closing the beta, or reaching the end date, removes the labels and stops new Founding vendors; the ones already given stay.</Muted>
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Switch label={open ? 'The beta is open' : 'The beta is closed'} value={open} disabled={busy} onChange={setOpen} />
        <Row><Field label="Last open day (year-month-day, optional)" value={ends} onChange={setEnds} placeholder="2027-03-31" maxLength={10} /></Row>
        <Muted>Targets for deciding when to end the beta. Leave empty for no target.</Muted>
        <Row>
          <Field kind="integer" label="Live vendors" inputMode="numeric" value={vendors} onChange={setVendors} maxLength={6} />
          <Field kind="integer" label="Finished jobs" inputMode="numeric" value={jobs} onChange={setJobs} maxLength={7} />
          <Field kind="integer" label="Repeat customers" inputMode="numeric" value={repeat} onChange={setRepeat} maxLength={6} />
        </Row>
        <Area label="Reward for Founding vendors after the beta (shown to them, up to 300 characters)" value={reward} onChange={setReward} rows={3} maxLength={300} />
        <Muted>The reward is only a promise shown to Founding vendors. Applying it (free Pro months, a discount) is done by hand when the beta ends.</Muted>
        {problem ? <Notice kind="error">{problem}</Notice> : null}
        <Row><Button label="Save beta settings" onClick={() => { void save(); }} disabled={busy} /></Row>
      </Card>
    </Shell>
  );
}
