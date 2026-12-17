"""Phase 36C: the customer sees the assigned driver. Plan: MASTER_PLAN Release 1.5 "Vendor's own drivers and team" (line 236): the customer sees the assigned
driver's name, photo and live pin. The live pin already works (a driver writes the same location row the vendor does); this adds the driver's name.
The photo is not possible yet: profiles have no photo column."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _i18nlib import I18nPatch

p = I18nPatch("174_customer-sees-driver")
p.create("apps/customer/src/components/OrderDriver.tsx", r"""import { useEffect, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import type { OrderView } from '@lelelolo/types';
import { Card } from '@lelelolo/ui';
import { useApis } from '../state/session';

/** When the vendor gave the order to a Team driver, the customer sees who it is (name only for now) while the order is active or finished. */
export const OrderDriver = ({ order }: { order: OrderView }) => {
  const t = useT();
  const apis = useApis();
  const [name, setName] = useState<string | null | undefined>(undefined); // undefined = loading, null = no driver or no name
  const assigned = order.assignedDriverId !== null && order.status !== 'requested' && order.status !== 'cancelled';
  useEffect(() => {
    if (!apis || !assigned) { setName(undefined); return; }
    void apis.orders.people(order.id).then((r) => setName(r.ok && r.data.driver ? r.data.driver.name : undefined));
  }, [apis, order.id, order.status, order.assignedDriverId, assigned]);
  if (!assigned || name === undefined) return null;
  return <Card><Text style={{ ...nativeText.h3 }}>{name !== null && name.trim() !== '' ? t('c.order.driver', { name }) : t('c.order.driverNoName')}</Text></Card>;
};
""")
O = "apps/customer/app/orders/[id].tsx"
p.replace_once(O, "import { OrderReview } from '../../src/components/OrderReview';\n", "import { OrderDriver } from '../../src/components/OrderDriver';\nimport { OrderReview } from '../../src/components/OrderReview';\n", done_if="OrderDriver }")
p.replace_once(O, "      {onTheWay ? <TrackingCard", "      <OrderDriver order={order} />\n      {onTheWay ? <TrackingCard", done_if="<OrderDriver order")
p.add('c.order.driver', 'Your driver: {{name}}', 'คนขับของคุณ: {{name}}')
p.add('c.order.driverNoName', 'A driver from the shop has this job.', 'คนขับจากร้านรับงานนี้อยู่')
p.replace_once("docs/STATUS.md", "- Phase 36B (2026-12-15):",
               "- Phase 36C (2026-12-15): the customer app order screen shows the assigned driver's name (`OrderDriver`; the live pin and distance already worked because a driver writes the same location row as the vendor). NOT built: the driver's photo (profiles have no photo column; needs a profile photo first), a push to the customer when a driver is assigned. Next: Phase 37, Master **Drivers** page and the role coverage check.\n- Phase 36B (2026-12-15):", done_if="Phase 36C (2026-12-15)")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n",
               "  == Unreleased (goes into the next major push) ==\n  2026-12-15  Phase 36C: the customer's order screen shows the name of the Team driver the vendor assigned (the live pin and distance already worked). Driver photo comes later.\n", done_if="Phase 36C: the customer")
p.finish()
