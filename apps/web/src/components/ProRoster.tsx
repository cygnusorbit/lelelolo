'use client';
import { useState } from 'react';
import { endOfLocalDayIso, futureDayProblem, ProRosterSchema } from '@lelelolo/types';
import { Button, Card, Field, Muted, Notice, Row, Select, Table } from './ui';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';

/** Vendors the signed-in staff member may manage, and who has Pro. Staff see their own franchise; the Master sees all approved vendors. */
export const ProRoster = () => {
  const client = getClient();
  const roster = useLoad(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    const { data, error } = await client.rpc('pro_roster');
    if (error) return { data: null, error };
    const parsed = ProRosterSchema.safeParse(data);
    return parsed.success ? { data: parsed.data, error: null } : { data: null, error: { message: 'The list could not be read.' } };
  });
  const { busy, message, run } = useAction();
  const [vendor, setVendor] = useState('');
  const [until, setUntil] = useState('');
  const list = roster.data ?? [];
  const untilProblem = futureDayProblem(until, 3);

  const grant = (date: string | null) =>
    run(async () => (client ? client.rpc('grant_pro', { p_vendor: vendor, p_until: date === null ? null : endOfLocalDayIso(date) }) : { error: { message: 'not connected' } }),
      date === null ? 'Pro ended' : 'Pro set. The vendor was told', roster.reload);

  return (
    <Card title="Vendors and Pro">
      <Muted>Give a vendor Pro until a date (within 3 years). When it passes, Pro tools switch off; the shop, reviews and order history stay. While "Everyone has Pro" is on (Master setting) the dates make no difference.</Muted>
      {roster.error ? <Notice kind="error">{roster.error}</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <Row>
        <Select label="Vendor" value={vendor} onChange={setVendor} options={[{ value: '', label: 'Choose a vendor' }, ...list.map((r) => ({ value: r.id, label: r.shop_name }))]} />
        <Field label="Pro until" type="date" value={until} onChange={setUntil} />
        <Button label="Give Pro" onClick={() => { void grant(until); }} disabled={busy || vendor === '' || until === '' || untilProblem !== null} />
        <Button label="End Pro" variant="secondary" onClick={() => { void grant(null); }} disabled={busy || vendor === ''} />
      </Row>
      {untilProblem ? <Notice kind="error">{untilProblem}</Notice> : null}
      <Table
        head={['Vendor', 'Pro now', 'Pro until']}
        empty="No vendors yet."
        loading={roster.loading}
        rows={list.map((r) => [r.shop_name, r.pro ? 'Yes' : 'No', r.pro_until ? new Date(r.pro_until).toLocaleDateString() : '–'])}
      />
    </Card>
  );
};
