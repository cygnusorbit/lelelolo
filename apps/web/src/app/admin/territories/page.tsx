'use client';
import { useEffect, useMemo, useState } from 'react';
import { parseTerritory, ringProblem, subdomainProblem, type LatLng, type RingProblem, type SubdomainProblem } from '@lelelolo/types';
import { Shell } from '../../../components/Shell';
import { TerritoryMap } from '../../../components/TerritoryMap';
import { Button, Card, Field, H2, Muted, Notice, Row, Select, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type FranchiseRow = { id: string; name: string; plan: 'standard' | 'white_label'; subdomain: string | null; territory: unknown };

const AREA_PROBLEMS: Record<RingProblem, string> = {
  count: 'An area needs at least 3 points.',
  range: 'A point is outside the map.',
  duplicate: 'Two points in a row are in the same place. Drag one away.',
  line: 'The points lie on a line. Add a point to make a shape.',
  crossing: 'The border crosses itself. Drag a point so the lines do not cross.',
};
const SUBDOMAIN_PROBLEMS: Record<SubdomainProblem, string> = {
  format: 'The web address needs 3 to 30 letters, numbers or hyphens, and cannot start or end with a hyphen.',
  reserved: 'That word is reserved. Choose another.',
};

/** Master: each franchise's plan and web address, and the area on the map that decides which franchise a customer or provider belongs to. */
export default function AdminTerritories() {
  const client = getClient();
  const list = useLoad<FranchiseRow[]>(async () => (client ? client.from('franchises').select('id, name, plan, subdomain, territory').eq('is_master', false).order('name') : { data: null, error: { message: 'not connected' } }));
  const [picked, setPicked] = useState('');
  const franchises = list.data ?? [];
  const current = franchises.find((f) => f.id === picked) ?? franchises[0] ?? null;
  const [plan, setPlan] = useState<'standard' | 'white_label'>('standard');
  const [subdomain, setSubdomain] = useState('');
  const [points, setPoints] = useState<LatLng[]>([]);
  const [problem, setProblem] = useState<string | null>(null);
  const planAction = useAction();
  const areaAction = useAction();

  useEffect(() => {
    if (!current) return;
    setPlan(current.plan); setSubdomain(current.subdomain ?? ''); setPoints(parseTerritory(current.territory) ?? []); setProblem(null);
  }, [current?.id, list.data]); // eslint-disable-line react-hooks/exhaustive-deps

  const others = useMemo(() => franchises.filter((f) => f.id !== current?.id).flatMap((f) => { const ring = parseTerritory(f.territory); return ring ? [{ id: f.id, name: f.name, ring }] : []; }), [franchises, current?.id]);

  const savePlan = () => {
    if (!client || !current) return;
    const bad = subdomainProblem(subdomain);
    if (bad) { setProblem(SUBDOMAIN_PROBLEMS[bad]); return; }
    setProblem(null);
    void planAction.run(() => client.rpc('set_franchise_plan', { p_franchise: current.id, p_plan: plan, p_subdomain: subdomain.trim().toLowerCase() === '' ? null : subdomain.trim().toLowerCase() }), 'Saved.', list.reload);
  };
  const saveArea = (ring: LatLng[] | null) => {
    if (!client || !current) return;
    if (ring) { const bad = ringProblem(ring); if (bad) { setProblem(AREA_PROBLEMS[bad]); return; } }
    setProblem(null);
    void areaAction.run(() => client.rpc('set_franchise_territory', { p_franchise: current.id, p_ring: ring }), ring ? 'Area saved. People who open the app inside it join this franchise.' : 'Area removed.', list.reload);
  };

  return (
    <Shell area="master" title="Territories and plans">
      <Card>
        <H2>Franchise</H2>
        <Muted>Each franchise has one area. Customers who open the app inside it join this franchise (unless they have an active order or request). Providers who save their shop location inside it join it too, until the shop is approved. Two areas can share a border but cannot overlap.</Muted>
        {list.error ? <Notice kind="error">{list.error}</Notice> : null}
        {franchises.length > 0 ? <Select label="Franchise" value={current?.id ?? ''} onChange={setPicked} options={franchises.map((f) => ({ value: f.id, label: f.name }))} /> : <Muted>{list.loading ? 'Loading…' : 'No franchises yet. Add one under Franchises and staff.'}</Muted>}
      </Card>
      {current ? (
        <>
          <Card>
            <H2>Plan and web address</H2>
            <Muted>White-label franchises can set their own app colours, name, logo and LINE account. The web address (for example sukhumvit for sukhumvit.lelelolo.com) is saved for later; no pages use it yet.</Muted>
            <Row>
              <Select label="Plan" value={plan} onChange={(v) => setPlan(v === 'white_label' ? 'white_label' : 'standard')} options={[{ value: 'standard', label: 'Standard' }, { value: 'white_label', label: 'White-label' }]} />
              <Field label="Web address" value={subdomain} onChange={setSubdomain} placeholder="sukhumvit" maxLength={30} />
            </Row>
            {planAction.message ? <Notice kind={planAction.message.kind}>{planAction.message.text}</Notice> : null}
            <Row><Button label={planAction.busy ? 'Saving…' : 'Save plan'} onClick={savePlan} disabled={planAction.busy} /></Row>
          </Card>
          <Card>
            <H2>Area on the map</H2>
            <Muted>Click the map to add points around the area, in order. Drag a point to move it. Other franchises' areas are shown in grey.</Muted>
            <TerritoryMap points={points} onChange={setPoints} others={others} />
            <Muted>{points.length === 0 ? 'No points yet.' : `${points.length} point${points.length === 1 ? '' : 's'}.`}</Muted>
            {problem ? <Notice kind="error">{problem}</Notice> : null}
            {areaAction.message ? <Notice kind={areaAction.message.kind}>{areaAction.message.text}</Notice> : null}
            <Row>
              <Button label="Undo last point" variant="secondary" onClick={() => setPoints((p) => p.slice(0, -1))} disabled={points.length === 0} />
              <Button label="Clear points" variant="secondary" onClick={() => setPoints([])} disabled={points.length === 0} />
              <Button label={areaAction.busy ? 'Saving…' : 'Save area'} onClick={() => saveArea(points)} disabled={areaAction.busy || points.length === 0} />
              <Button label="Remove saved area" variant="secondary" onClick={() => saveArea(null)} disabled={areaAction.busy || parseTerritory(current.territory) === null} />
            </Row>
          </Card>
        </>
      ) : null}
      <Card>
        <H2>All franchises</H2>
        <Table head={['Name', 'Plan', 'Web address', 'Area']} empty="No franchises yet." loading={list.loading} rows={franchises.map((f) => [f.name, f.plan === 'white_label' ? 'White-label' : 'Standard', f.subdomain ?? '—', parseTerritory(f.territory) ? 'Drawn' : 'Not drawn'])} />
      </Card>
    </Shell>
  );
}
