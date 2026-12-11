'use client';
import { useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, H2, Muted, Notice, Row, Switch, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Category = { id: string; group_name: string; name: string; instant_request: boolean; active: boolean };

export default function Categories() {
  const client = getClient();
  const { data, error, loading, reload } = useLoad<Category[]>(async () => (client ? client.from('categories').select('id, group_name, name, instant_request, active').order('group_name').order('name') : { data: null, error: { message: 'not connected' } }));
  const [group, setGroup] = useState('');
  const [name, setName] = useState('');
  const { busy, message, run } = useAction();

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
    </Shell>
  );
}
