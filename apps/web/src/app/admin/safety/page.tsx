'use client';
import { useEffect, useState } from 'react';
import { AccountSettingsRowSchema, toAccountSettings, type AccountSettings } from '@lelelolo/types';
import { Shell } from '../../../components/Shell';
import { SosAlerts } from '../../../components/SosAlerts';
import { Button, Card, Field, Muted, Notice, Row } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Form = { police: string; ambulance: string; phone: string; email: string; places: string; contacts: string };
const toForm = (s: AccountSettings): Form => ({ police: s.policeNumber, ambulance: s.ambulanceNumber, phone: s.supportPhone ?? '', email: s.supportEmail ?? '', places: String(s.maxSavedPlaces), contacts: String(s.maxEmergencyContacts) });
const whole = (s: string, min: number, max: number) => /^\d+$/.test(s.trim()) && Number(s) >= min && Number(s) <= max;

/** Master: the numbers and contacts the apps' Safety Centre and Help Centre show, list limits, and every SOS alert. */
export default function AdminSafety() {
  const client = getClient();
  const settings = useLoad<unknown>(async () => (client ? client.from('account_settings').select('police_number, ambulance_number, support_phone, support_email, max_saved_places, max_emergency_contacts').maybeSingle() : { data: null, error: { message: 'not connected' } }));
  const [form, setForm] = useState<Form | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const { busy, message, run } = useAction();
  useEffect(() => { const p = AccountSettingsRowSchema.safeParse(settings.data); if (p.success) setForm(toForm(toAccountSettings(p.data))); }, [settings.data]);
  const set = (patch: Partial<Form>) => setForm((f) => (f ? { ...f, ...patch } : f));
  const save = () => {
    if (!client || !form) return;
    setProblem(null);
    if (!/^\d{3,6}$/.test(form.police.trim()) || !/^\d{3,6}$/.test(form.ambulance.trim())) { setProblem('Emergency numbers are 3 to 6 digits, for example 191 and 1669.'); return; }
    if (!whole(form.places, 1, 100) || !whole(form.contacts, 1, 20)) { setProblem('Saved places: 1 to 100. Emergency contacts: 1 to 20.'); return; }
    void run(() => client.rpc('set_account_settings', {
      p_police: form.police.trim(), p_ambulance: form.ambulance.trim(), p_support_phone: form.phone.trim(), p_support_email: form.email.trim(),
      p_max_places: Number(form.places), p_max_contacts: Number(form.contacts),
    }), 'Saved. The apps show the new numbers the next time the screen opens.', settings.reload);
  };
  return (
    <Shell area="master" title="Safety and help">
      <Card title="Emergency numbers and help contact">
        <Muted>The Safety Centre in both apps offers to call these numbers after someone presses SOS. The Help Centre shows the support phone and email (leave them empty to hide them).</Muted>
        {settings.error ? <Notice kind="error">{settings.error}</Notice> : null}
        {form ? (
          <>
            <Field kind="integer" label="Police" value={form.police} onChange={(v) => set({ police: v })} inputMode="numeric" maxLength={6} />
            <Field kind="integer" label="Ambulance" value={form.ambulance} onChange={(v) => set({ ambulance: v })} inputMode="numeric" maxLength={6} />
            <Field kind="phone" label="Support phone (optional)" value={form.phone} onChange={(v) => set({ phone: v })} inputMode="tel" maxLength={20} placeholder="+66 2 123 4567" />
            <Field kind="email" label="Support email (optional)" value={form.email} onChange={(v) => set({ email: v })} type="email" maxLength={254} placeholder="help@example.com" />
            <Field kind="integer" label="Most saved places per person" value={form.places} onChange={(v) => set({ places: v })} inputMode="numeric" maxLength={3} />
            <Field kind="integer" label="Most emergency contacts per person" value={form.contacts} onChange={(v) => set({ contacts: v })} inputMode="numeric" maxLength={2} />
            {problem ? <Notice kind="error">{problem}</Notice> : null}
            {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
            <Row><Button label={busy ? 'Saving…' : 'Save'} onClick={save} disabled={busy} /></Row>
          </>
        ) : <Muted>Loading…</Muted>}
      </Card>
      <SosAlerts />
    </Shell>
  );
}
