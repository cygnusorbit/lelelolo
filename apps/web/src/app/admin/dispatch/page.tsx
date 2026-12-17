'use client';
import { useEffect, useState } from 'react';
import { DispatchRowSchema, parseDispatchDraft, toDispatchDraft, toDispatchSettings, type DispatchDraft, type DispatchProblem } from '@lelelolo/types';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, H2, Muted, Notice, Row } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

const PROBLEMS: Record<DispatchProblem, string> = {
  distance: 'Each search distance is between 0.5 and 50 km, for example 3.',
  distanceOrder: 'Each search distance must be larger than the one before it.',
  widenRange: 'The first widening is 30 to 540 seconds after the request. The second is 60 to 570 seconds.',
  widenOrder: 'The second widening must come after the first.',
  leadRange: 'The "leave now" reminder is 5 to 240 minutes before the booked time.',
  graceRange: 'The "running late" warning is 1 to 60 minutes after the booked time.',
};

/** Master: how Request now searches and rings vendors, and when booked-slot reminders go out. */
export default function AdminDispatch() {
  const client = getClient();
  const settings = useLoad<unknown>(async () => (client ? client.from('dispatch_settings').select('radius_1_m, radius_2_m, radius_3_m, widen_1_seconds, widen_2_seconds, leave_lead_minutes, late_grace_minutes').maybeSingle() : { data: null, error: { message: 'not connected' } }));
  const [form, setForm] = useState<DispatchDraft | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const { busy, message, run } = useAction();
  useEffect(() => { const p = DispatchRowSchema.safeParse(settings.data); if (p.success) setForm(toDispatchDraft(toDispatchSettings(p.data))); }, [settings.data]);
  const set = (patch: Partial<DispatchDraft>) => setForm((f) => (f ? { ...f, ...patch } : f));
  const save = () => {
    if (!client || !form) return;
    const parsed = parseDispatchDraft(form);
    if (!parsed.ok) { setProblem(PROBLEMS[parsed.problem]); return; }
    setProblem(null);
    void run(() => client.rpc('set_dispatch_settings', parsed.args), 'Saved. New requests and reminders use these numbers from now on.', settings.reload);
  };
  return (
    <Shell area="master" title="Request now and reminders">
      <Card title="How far a request searches">
        <Muted>When a customer sends a Request now, every approved, online vendor of that category inside the first distance gets a ringing push straight away. The search then widens, and the vendors who are newly in range get a push too. Nobody is rung twice for the same request. A request stays open for 10 minutes.</Muted>
        {settings.error ? <Notice kind="error">{settings.error}</Notice> : null}
        {form ? (
          <>
            <Row>
              <Field label="First distance (km)" value={form.radius1Km} onChange={(v) => set({ radius1Km: v })} inputMode="decimal" maxLength={6} />
              <Field label="Second distance (km)" value={form.radius2Km} onChange={(v) => set({ radius2Km: v })} inputMode="decimal" maxLength={6} />
              <Field label="Last distance (km)" value={form.radius3Km} onChange={(v) => set({ radius3Km: v })} inputMode="decimal" maxLength={6} />
            </Row>
            <Row>
              <Field kind="integer" label="Widen to the second distance after (seconds)" value={form.widen1Seconds} onChange={(v) => set({ widen1Seconds: v })} inputMode="numeric" maxLength={3} />
              <Field kind="integer" label="Widen to the last distance after (seconds)" value={form.widen2Seconds} onChange={(v) => set({ widen2Seconds: v })} inputMode="numeric" maxLength={3} />
            </Row>
            <H2>Booked-slot reminders</H2>
            <Muted>The vendor gets a "time to leave" reminder before an accepted booking starts. If the vendor has still not tapped On my way after the start time and the grace below, the customer is warned that the vendor may be late, and the vendor is told too. Each is sent once per booking. The reminders are checked once a minute.</Muted>
            <Row>
              <Field kind="integer" label="Remind the vendor this many minutes before" value={form.leaveLeadMinutes} onChange={(v) => set({ leaveLeadMinutes: v })} inputMode="numeric" maxLength={3} />
              <Field kind="integer" label="Warn about lateness this many minutes after the start" value={form.lateGraceMinutes} onChange={(v) => set({ lateGraceMinutes: v })} inputMode="numeric" maxLength={2} />
            </Row>
            {problem ? <Notice kind="error">{problem}</Notice> : null}
            {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
            <Row><Button label={busy ? 'Saving…' : 'Save'} onClick={save} disabled={busy} /></Row>
          </>
        ) : <Muted>Loading…</Muted>}
      </Card>
    </Shell>
  );
}
