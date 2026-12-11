'use client';
import { useState } from 'react';
import { Shell } from '../../components/Shell';
import { Stats } from '../../components/Stats';
import { VendorQueue } from '../../components/VendorQueue';

export default function AdminHome() {
  const [changes, setChanges] = useState(0);
  return (
    <Shell area="master" title="Overview">
      <Stats franchiseId={null} refreshKey={changes} />
      <VendorQueue franchiseId={null} onChanged={() => setChanges((n) => n + 1)} />
    </Shell>
  );
}
