'use client';
import { useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, H2, Muted, Notice, Row, Select, Table } from '../../../components/ui';
import { toE164 } from '../../../lib/access';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Franchise = { id: string; name: string; plan: 'standard' | 'white_label'; is_master: boolean };
const PLANS = [{ value: 'standard', label: 'Standard' }, { value: 'white_label', label: 'White-label' }];
const ROLES = [{ value: 'franchise', label: 'Franchise staff' }, { value: 'affiliate', label: 'Affiliate' }, { value: 'customer', label: 'Customer' }];

export default function Franchises() {
  const client = getClient();
  const { data, error, loading, reload } = useLoad<Franchise[]>(async () => (client ? client.from('franchises').select('id, name, plan, is_master').order('name') : { data: null, error: { message: 'not connected' } }));
  const [name, setName] = useState('');
  const [plan, setPlan] = useState('standard');
  const create = useAction();
  const [phone, setPhone] = useState('');
  const [role, setRole] = useState('franchise');
  const [franchise, setFranchise] = useState('');
  const assign = useAction();
  const real = (data ?? []).filter((f) => !f.is_master);

  const add = async () => {
    if (!client || name.trim() === '') return;
    const ok = await create.run(async () => client.from('franchises').insert({ name: name.trim(), plan }), 'Franchise added', reload);
    if (ok) setName('');
  };
  const setRoleFor = async () => {
    const e164 = toE164(phone);
    if (!client || !e164) return;
    const found = await client.from('profiles').select('id').eq('phone', e164).maybeSingle();
    if (found.error || !found.data) { await assign.run(async () => ({ error: { message: 'user not found' } }), 'Role updated'); return; }
    await assign.run(async () => client.rpc('set_user_role', { p_user: (found.data as { id: string }).id, p_role: role, p_franchise: role === 'franchise' ? (franchise || real[0]?.id || null) : null }), 'Role updated');
  };

  return (
    <Shell area="master" title="Franchises and staff">
      <Card>
        <H2>Franchises</H2>
        {error ? <Notice kind="error">{error}</Notice> : null}
        <Table head={['Name', 'Plan']} empty="No franchises yet." loading={loading} rows={real.map((f) => [f.name, f.plan === 'white_label' ? 'White-label' : 'Standard'])} />
        <Row>
          <Field label="New franchise name" value={name} onChange={setName} maxLength={80} />
          <Select label="Plan" value={plan} onChange={setPlan} options={PLANS} />
          <Button label="Add franchise" onClick={() => { void add(); }} disabled={create.busy || name.trim() === ''} />
        </Row>
        {create.message ? <Notice kind={create.message.kind}>{create.message.text}</Notice> : null}
      </Card>
      <Card>
        <H2>Give someone a role</H2>
        <Muted>The person must have signed in once (in an app or on this website) so their account exists.</Muted>
        <Row>
          <Field label="Their phone number" value={phone} onChange={setPhone} type="tel" inputMode="tel" placeholder="081 234 5678" />
          <Select label="Role" value={role} onChange={setRole} options={ROLES} />
          {role === 'franchise' ? <Select label="Franchise" value={franchise || real[0]?.id || ''} onChange={setFranchise} options={real.map((f) => ({ value: f.id, label: f.name }))} /> : null}
          <Button label="Save role" onClick={() => { void setRoleFor(); }} disabled={assign.busy || toE164(phone) === null} />
        </Row>
        {assign.message ? <Notice kind={assign.message.kind}>{assign.message.text}</Notice> : null}
      </Card>
    </Shell>
  );
}
