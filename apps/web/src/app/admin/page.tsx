'use client';
import { Shell } from '../../components/Shell';
import { Stats } from '../../components/Stats';
import { VendorQueue } from '../../components/VendorQueue';

export default function AdminHome() {
  return (
    <Shell area="master" title="Overview">
      <Stats franchiseId={null} />
      <VendorQueue franchiseId={null} />
    </Shell>
  );
}
