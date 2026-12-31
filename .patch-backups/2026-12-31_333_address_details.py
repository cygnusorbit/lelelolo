"""Patch 333 - Address details (migration 0119): on a delivery order the customer writes the building, floor and a note; the vendor sees it after accepting,
and the driver the job is assigned to sees it in the Driver app. Task 1 of docs/superpowers/plans/2026-12-30-lalamove-delivery.md.
Follows docs/MASTER_PLAN.md section 7, "Delivery fee and Minimum order", and section 2 (nobody sees an exact place before it is needed). The migration is only written, not applied.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_333_address_details.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch
p = Patch('333_address_details')


def before(rel, anchor, text, done_if):
    p.replace_once(rel, anchor, text + anchor, done_if=done_if)


def after(rel, anchor, text, done_if):
    p.replace_once(rel, anchor, anchor + text, done_if=done_if)


# ===== Database =====
p.create('supabase/migrations/0119_address_details.sql', r'''-- 0119: Address details of a delivery order (building, floor, a note for the driver). Plan: section 7, "Delivery fee and Minimum order"; section 2 for who may see it.
-- Kept apart from orders, like order_private_location: the vendor reads it only after accepting, a Team driver only while the job is assigned to them.
-- Shop staff, the franchise and the Master do not read it. Only the customer writes it, through the function below, until the order is On my way.
create table order_address (
  order_id uuid primary key references orders(id) on delete cascade,
  details text not null check (char_length(btrim(details)) between 1 and 300),
  updated_at timestamptz not null default now()
);
alter table order_address enable row level security;
revoke all on order_address from anon, authenticated;
grant select on order_address to authenticated;
create policy order_address_customer on order_address for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and o.customer_id = auth.uid()));
-- The same rule as private_loc_vendor_after_accept (0048).
create policy order_address_vendor_after_accept on order_address for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver)) and o.status <> 'requested' and o.status <> 'cancelled'));

-- Empty text removes the details.
create function public.set_order_address(p_order uuid, p_details text) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; txt text := btrim(coalesce(p_details, ''));
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order for update;
  if o.id is null or o.customer_id <> auth.uid() then raise exception 'order not found'; end if;
  if o.fulfilment <> 'delivery' then raise exception 'address details are for delivery orders'; end if;
  if o.status not in ('requested', 'accepted') then raise exception 'the address details can no longer change'; end if;
  if char_length(txt) > 300 then raise exception 'the address details are too long'; end if;
  if txt = '' then
    delete from order_address where order_id = p_order;
  else
    insert into order_address (order_id, details) values (p_order, txt)
    on conflict (order_id) do update set details = excluded.details, updated_at = now();
  end if;
end $$;
revoke all on function public.set_order_address(uuid, text) from public, anon;
grant execute on function public.set_order_address(uuid, text) to authenticated;

-- Live updates on an open order page (skipped where the realtime publication does not exist, e.g. the test engine). Same pattern as 0003.
do $$ begin
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime') then
    alter publication supabase_realtime add table order_address;
  end if;
end $$;
''')
after('packages/db-tests/src/harness.ts', "  await db.exec(migration('0118_visitor_offers.sql'));\n", "  await db.exec(migration('0119_address_details.sql'));\n", '0119_address_details.sql')
p.create('packages/db-tests/src/addressDetails.test.ts', r'''import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
let driver: string;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const internal = (sql: string) => su(`select set_config('app.order_internal', '1', false); ${sql}; select set_config('app.order_internal', '', false)`);
const save = (who: string | 'anon', details: string | null, order: string = ID.orderA) => errorOf(db, who, `select public.set_order_address('${order}', ${details === null ? 'null' : `'${details}'`})`);
const read = async (who: string) => (await as<{ details: string }>(db, who, `select details from order_address where order_id = '${ID.orderA}'`)).map((r) => r.details);
const move = (to: string) => internal(`update orders set status = '${to}' where id = '${ID.orderA}'`);

beforeEach(async () => {
  db = await makeDb();
  await internal(`update orders set fulfilment = 'delivery' where id = '${ID.orderA}'`);
  const u = await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('0899990001', '{"role":"vendor"}'::jsonb) returning id`);
  driver = u.rows[0]!.id;
  const token = (await as<{ t: string }>(db, ID.vendorA, 'select public.create_team_invite() as t'))[0]!.t;
  await as(db, driver, `select public.accept_team_invite('${token}')`);
});

describe('Address details of a delivery order', () => {
  it('the customer saves, reads, changes and removes their own', async () => {
    expect(await save(ID.custA, '  Tower B, floor 12  ')).toBeNull();
    expect(await read(ID.custA)).toEqual(['Tower B, floor 12']);
    expect(await save(ID.custA, 'Tower C')).toBeNull();
    expect(await read(ID.custA)).toEqual(['Tower C']);
    expect(await save(ID.custA, '   ')).toBeNull();
    expect(await read(ID.custA)).toEqual([]);
  });
  it('nobody else can write them, and nobody can write the table directly', async () => {
    for (const who of [ID.custA2, ID.vendorA, ID.staffA, ID.master]) expect(await save(who, 'x')).toMatch(/order not found/);
    expect(await save('anon', 'x')).toMatch(/permission denied/);
    expect(await errorOf(db, ID.custA, `insert into order_address (order_id, details) values ('${ID.orderA}', 'x')`)).toMatch(/permission denied/);
    await save(ID.custA, 'Tower B');
    expect(await errorOf(db, ID.vendorA, `update order_address set details = 'y'`)).toMatch(/permission denied/);
    expect(await errorOf(db, ID.custA, `delete from order_address`)).toMatch(/permission denied/);
  });
  it('the vendor reads them only after accepting, a driver only while assigned, others never', async () => {
    await save(ID.custA, 'Tower B');
    expect(await read(ID.vendorA)).toEqual([]);
    await move('accepted');
    expect(await read(ID.vendorA)).toEqual(['Tower B']);
    expect(await read(driver)).toEqual([]);
    await as(db, ID.vendorA, `select public.assign_order('${ID.orderA}', '${driver}')`);
    expect(await read(driver)).toEqual(['Tower B']);
    for (const who of [ID.custA2, ID.vendorA2, ID.vendorB, ID.staffA, ID.master]) expect(await read(who)).toEqual([]);
    expect(await errorOf(db, 'anon', 'select * from order_address')).toMatch(/permission denied/);
    await as(db, ID.vendorA, `select public.assign_order('${ID.orderA}', null)`);
    expect(await read(driver)).toEqual([]);
  });
  it('the vendor no longer reads them once the order is cancelled', async () => {
    await save(ID.custA, 'Tower B');
    await move('accepted'); await move('cancelled');
    expect(await read(ID.vendorA)).toEqual([]);
    expect(await read(ID.custA)).toEqual(['Tower B']);
  });
  it('can be changed until the driver is on the way', async () => {
    await move('accepted');
    expect(await save(ID.custA, 'Tower B')).toBeNull();
    await move('on_the_way');
    expect(await save(ID.custA, 'Tower C')).toMatch(/address details can no longer change/);
    expect(await read(ID.custA)).toEqual(['Tower B']);
  });
  it('are only for delivery, and at most 300 letters', async () => {
    expect(await save(ID.custA, 'ก'.repeat(300))).toBeNull();
    expect(await save(ID.custA, 'a'.repeat(301))).toMatch(/address details are too long/);
    for (const way of ['pickup', 'at_my_place']) {
      await internal(`update orders set fulfilment = '${way}' where id = '${ID.orderA}'`);
      expect(await save(ID.custA, 'Tower B')).toMatch(/address details are for delivery orders/);
    }
  });
});
''')

# ===== Rules and wording =====
O = 'packages/types/src/orderView.ts'
after(O, "export const customerCanCancel = (status: OrderStatus): boolean => canTransition(status, 'cancelled');\n", """
/** The longest Address details the database keeps (migration 0119). */
export const ADDRESS_DETAILS_MAX = 300;
/** The customer may write or change the Address details of a delivery until the order is On my way. */
export const canChangeAddress = (order: Pick<OrderView, 'status' | 'fulfilment'>): boolean => order.fulfilment === 'delivery' && (order.status === 'requested' || order.status === 'accepted');
/** The vendor and the assigned driver see the Address details once the order is accepted (the database hides them before). */
export const showsAddress = (order: Pick<OrderView, 'status' | 'fulfilment'>): boolean => order.fulfilment === 'delivery' && order.status !== 'requested' && order.status !== 'cancelled';
""", 'export const canChangeAddress')
after(O, "    [/the delivery fee changed/i, 'err.dlvChanged'],\n", """    [/address details are for delivery/i, 'err.addrDeliveryOnly'],
    [/address details can no longer change/i, 'err.addrLocked'],
    [/address details are too long/i, 'err.addrTooLong'],
""", 'err.addrLocked')
p.create('packages/types/src/addressDetails.test.ts', """import { describe, expect, it } from 'vitest';
import { canChangeAddress, friendlyOrderError, showsAddress, type OrderView } from './index';

const order = (status: OrderView['status'], fulfilment: OrderView['fulfilment'] = 'delivery') => ({ status, fulfilment });

describe('Address details', () => {
  it('the customer may change them on a delivery until it is On my way', () => {
    expect((['requested', 'accepted'] as const).every((s) => canChangeAddress(order(s)))).toBe(true);
    expect((['on_the_way', 'arrived', 'started', 'done', 'cancelled'] as const).some((s) => canChangeAddress(order(s)))).toBe(false);
    expect(canChangeAddress(order('requested', 'pickup'))).toBe(false);
    expect(canChangeAddress(order('requested', null))).toBe(false);
  });
  it('the vendor and the driver see them on a delivery after it is accepted', () => {
    expect((['accepted', 'on_the_way', 'arrived', 'started', 'done'] as const).every((s) => showsAddress(order(s)))).toBe(true);
    expect((['requested', 'cancelled'] as const).some((s) => showsAddress(order(s)))).toBe(false);
    expect(showsAddress(order('accepted', 'at_my_place'))).toBe(false);
  });
  it('database answers become plain words', () => {
    const general = friendlyOrderError('something nobody expected');
    for (const m of ['address details are for delivery orders', 'the address details can no longer change', 'the address details are too long']) expect(friendlyOrderError(m)).not.toBe(general);
  });
});
""")
for lang, anchor, words in (
    ('en', "  'order.deliveryFee': 'Delivery fee',\n", """  'addr.title': 'Address details',
  'addr.hint': 'Building, floor, room, a note for the driver',
  'addr.private': 'The vendor sees this after they accept your order. A driver sees it when the job is theirs.',
  'addr.none': 'The customer has not added any.',
  'addr.saved': 'Address details saved.',
  'addr.notSaved': 'Your order was placed, but the Address details were not saved. Write them again here.',
"""),
    ('th', "  'order.deliveryFee': 'ค่าจัดส่ง',\n", """  'addr.title': 'รายละเอียดที่อยู่',
  'addr.hint': 'อาคาร ชั้น ห้อง หรือข้อความถึงคนขับ',
  'addr.private': 'ร้านจะเห็นหลังจากรับคำสั่งซื้อแล้ว คนขับจะเห็นเมื่อได้รับมอบหมายงานนี้',
  'addr.none': 'ลูกค้ายังไม่ได้เพิ่ม',
  'addr.saved': 'บันทึกรายละเอียดที่อยู่แล้ว',
  'addr.notSaved': 'สั่งซื้อแล้ว แต่ยังไม่ได้บันทึกรายละเอียดที่อยู่ กรุณาเขียนอีกครั้งที่นี่',
"""),
):
    after(f'packages/i18n/src/messages/{lang}.ts', anchor, words, "'addr.title'")
after('packages/i18n/src/messages/en.ts', "  'err.dlvChanged': 'The delivery fee changed. Check it and place the order again.',\n", """  'err.addrDeliveryOnly': 'Address details are only for orders that are delivered.',
  'err.addrLocked': 'The order is already on its way, so the Address details can no longer change. Use the chat.',
  'err.addrTooLong': 'The Address details are too long.',
""", "'err.addrLocked'")
after('packages/i18n/src/messages/th.ts', "  'err.dlvChanged': 'ค่าจัดส่งเปลี่ยนแล้ว กรุณาตรวจสอบและสั่งอีกครั้ง',\n", """  'err.addrDeliveryOnly': 'รายละเอียดที่อยู่ใช้เฉพาะคำสั่งซื้อแบบจัดส่ง',
  'err.addrLocked': 'คำสั่งซื้อกำลังเดินทาง จึงแก้ไขรายละเอียดที่อยู่ไม่ได้แล้ว กรุณาใช้แชท',
  'err.addrTooLong': 'รายละเอียดที่อยู่ยาวเกินไป',
""", "'err.addrLocked'")

# ===== Reading and saving =====
A = 'packages/supabase/src/orders.ts'
before(A, "  async setStatus(orderId: string, status: OrderStatus): Promise<ApiResult<true>> {\n", """  /** The Address details of a delivery (migration 0119), or null when there are none or this person may not see them. */
  async address(orderId: string): Promise<ApiResult<string | null>> {
    const { data, error } = await client.from('order_address').select('details').eq('order_id', orderId).maybeSingle();
    if (error) return failed(error);
    if (data === null) return ok(null);
    const row = AddressRow.safeParse(data);
    return row.success ? ok(row.data.details) : unexpected();
  },

  /** Customer: write, change or (with empty text) remove the Address details. */
  async setAddress(orderId: string, details: string): Promise<ApiResult<true>> {
    const { error } = await client.rpc('set_order_address', { p_order: orderId, p_details: details });
    return error ? failed(error) : ok(true);
  },

""", 'async setAddress(')
after(A, "const BusyRow = z.object({ start_at: z.string(), end_at: z.string() });\n", "const AddressRow = z.object({ details: z.string() });\n", 'const AddressRow')
after(A, "      .on('postgres_changes', { event: '*', schema: 'public', table: 'order_photos' }, onChange)\n", "      .on('postgres_changes', { event: '*', schema: 'public', table: 'order_address' }, onChange)\n", "table: 'order_address'")
p.create('packages/supabase/src/address.test.ts', """import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createOrdersApi } from './orders';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const fake = (answer: { data?: unknown; error?: { message: string } }) => {
  const done = Promise.resolve({ data: answer.data ?? null, error: answer.error ?? null });
  const rpc = vi.fn(() => done);
  const eq = vi.fn(() => ({ maybeSingle: () => done }));
  const from = vi.fn(() => ({ select: () => ({ eq }) }));
  return { api: createOrdersApi({ rpc, from } as unknown as SupabaseClient), rpc, from, eq };
};

describe('Address details api', () => {
  it('reads the details, and null when there are none', async () => {
    const f = fake({ data: { details: 'Tower B' } });
    expect(await f.api.address(ID)).toEqual({ ok: true, data: 'Tower B' });
    expect(f.from).toHaveBeenCalledWith('order_address');
    expect(f.eq).toHaveBeenCalledWith('order_id', ID);
    expect(await fake({}).api.address(ID)).toEqual({ ok: true, data: null });
  });
  it('saves through the database function and shows its refusal in plain words', async () => {
    const f = fake({});
    expect(await f.api.setAddress(ID, 'Tower B')).toEqual({ ok: true, data: true });
    expect(f.rpc).toHaveBeenCalledWith('set_order_address', { p_order: ID, p_details: 'Tower B' });
    expect(await fake({ error: { message: 'the address details can no longer change' } }).api.setAddress(ID, 'x')).toMatchObject({ ok: false, message: expect.stringContaining('on its way') });
  });
});
""")
H = 'packages/supabase/src/hooks.ts'
before(H, "  /** The messages inbox. The Messages tab calls reload each time it comes into view. */\n", """  /** The Address details of a delivery, refreshed with the order. `details` is undefined until the first answer; `enabled` false asks nothing. */
  const useOrderAddress = (orderId: string, enabled: boolean) => {
    const apis = useApis();
    const [details, setDetails] = useState<string | null | undefined>(undefined);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis || !enabled) return;
      const r = await apis.orders.address(orderId);
      if (r.ok) { setDetails(r.data); setError(null); } else setError(r.message);
    }, [apis, orderId, enabled]);
    useEffect(() => {
      void reload();
      return apis && enabled ? apis.orders.subscribe(() => { void reload(); }) : undefined;
    }, [apis, enabled, reload]);
    return { details, error, reload };
  };

""", 'const useOrderAddress')
p.replace_once(H, "useOrderPhotos, useInbox, useHomeWidgets };\n", "useOrderPhotos, useOrderAddress, useInbox, useHomeWidgets };\n")
p.replace_once('apps/customer/src/state/session.ts', 'useOrderPhotos, useVendorReviews,', 'useOrderPhotos, useOrderAddress, useVendorReviews,')
p.replace_once('apps/vendor/src/state/AuthProvider.tsx', 'useOrderPhotos, useCategories,', 'useOrderPhotos, useOrderAddress, useCategories,')
p.replace_once('apps/driver/src/state/AuthProvider.tsx', 'useOrderPhotos, useNotifications,', 'useOrderPhotos, useOrderAddress, useNotifications,')

# ===== Screens =====
V = 'packages/ui/src/OrderViews.tsx'
before(V, "export type OrderDetailViewProps = {\n", """/** The Address details of a delivery, to read (vendor and driver; the customer once they can no longer change). Undefined while loading shows nothing. */
export const AddressDetailsCard = ({ details, error }: { details: string | null | undefined; error?: string | null }) => (details === undefined && !error ? null : (
  <Card>
    <H2>{translate('addr.title')}</H2>
    {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text>
      : details ? <Text selectable style={{ ...nativeText.body }}>{details}</Text> : <Muted>{translate('addr.none')}</Muted>}
  </Card>
));

""", 'export const AddressDetailsCard')
p.create('apps/customer/src/components/OrderAddress.tsx', """import { useEffect, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText } from '@lelelolo/tokens';
import { ADDRESS_DETAILS_MAX, canChangeAddress, type OrderView } from '@lelelolo/types';
import { AddressDetailsCard, Button, Card, TextField } from '@lelelolo/ui';
import { useApis, useOrderAddress } from '../state/session';

/** Address details on the customer's own delivery order: written and changed until it is On my way, then only shown. `notSaved`: placing the order worked but saving these did not. */
export const OrderAddress = ({ order, notSaved }: { order: OrderView; notSaved: boolean }) => {
  const t = useT();
  const apis = useApis();
  const { details, error, reload } = useOrderAddress(order.id, order.fulfilment === 'delivery');
  const [draft, setDraft] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ text: string; bad: boolean } | null>(null);
  useEffect(() => { if (notSaved) setMessage({ text: t('addr.notSaved'), bad: true }); }, [notSaved, t]);

  if (order.fulfilment !== 'delivery') return null;
  if (!canChangeAddress(order)) return details ? <AddressDetailsCard details={details} /> : null;
  if (details === undefined && !error) return null;
  const saved = details ?? '';
  const text = draft ?? saved;
  const save = async () => {
    if (!apis) return;
    setBusy(true); setMessage(null);
    const r = await apis.orders.setAddress(order.id, text);
    if (r.ok) { await reload(); setDraft(null); }
    setBusy(false);
    setMessage(r.ok ? { text: t('addr.saved'), bad: false } : { text: r.message, bad: true });
  };
  return (
    <Card>
      <TextField label={t('addr.title')} placeholder={t('addr.hint')} value={text} onChangeText={(v) => { setDraft(v); setMessage(null); }} maxLength={ADDRESS_DETAILS_MAX} multiline />
      <Text style={{ ...nativeText.caption }}>{t('addr.private')}</Text>
      <Button label={busy ? t('common.saving') : t('common.save')} variant="secondary" disabled={busy || text.trim() === saved} onPress={() => { void save(); }} />
      {message ?? error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.body, color: message && !message.bad ? colors.success : colors.danger }}>{message?.text ?? error}</Text> : null}
    </Card>
  );
};
""")
C = 'apps/customer/app/orders/[id].tsx'
p.replace_once(C, "import { OrderDriver } from '../../src/components/OrderDriver';\n", "import { OrderAddress } from '../../src/components/OrderAddress';\nimport { OrderDriver } from '../../src/components/OrderDriver';\n")
p.replace_once(C, "  const { id } = useLocalSearchParams<{ id: string }>();\n", "  const { id, addressNotSaved } = useLocalSearchParams<{ id: string; addressNotSaved?: string }>();\n")
p.replace_once(C, "      <OrderDriver order={order} />\n", "      <OrderAddress order={order} notSaved={addressNotSaved === '1'} />\n      <OrderDriver order={order} />\n")
S = 'apps/customer/app/order/[vendorId].tsx'
p.replace_once(S, "import {\n  bookableStarts,", "import {\n  ADDRESS_DETAILS_MAX, bookableStarts,")
after(S, "  const [shareLocation, setShareLocation] = useState(false);\n", "  const [addressDetails, setAddressDetails] = useState('');\n", 'setAddressDetails] = useState')
p.replace_once(S, """    setPlacing(false);
    if (r.ok) { analytics.track('order_placed', { app: 'customer' }); router.replace({ pathname: '/orders/[id]', params: { id: r.data } }); }
    else setError(r.message);
""", """    // The order exists from here on: when only the Address details fail to save, its page says so and offers the field again.
    const address = r.ok && way === 'delivery' && addressDetails.trim() !== '' ? await apis.orders.setAddress(r.data, addressDetails) : null;
    setPlacing(false);
    if (r.ok) { analytics.track('order_placed', { app: 'customer' }); router.replace({ pathname: '/orders/[id]', params: address && !address.ok ? { id: r.data, addressNotSaved: '1' } : { id: r.data } }); }
    else setError(r.message);
""")
after(S, """            {source === 'gps' ? t('c.place.roughArea') : t('c.place.locationOff')}
          </Text>
""", """          {way === 'delivery' ? (
            <>
              <TextField label={t('addr.title')} placeholder={t('addr.hint')} value={addressDetails} onChangeText={setAddressDetails} maxLength={ADDRESS_DETAILS_MAX} multiline />
              <Text style={{ ...nativeText.caption }}>{t('addr.private')}</Text>
            </>
          ) : null}
""", 'onChangeText={setAddressDetails}')

W = 'apps/vendor/app/orders/[id].tsx'
p.replace_once(W, "import { canProposeExtra, photoKinds, photoLabel, vendorActions, type OrderAction } from '@lelelolo/types';", "import { canProposeExtra, photoKinds, photoLabel, showsAddress, vendorActions, type OrderAction } from '@lelelolo/types';")
p.replace_once(W, "import { Button, Card, OrderDetailView,", "import { AddressDetailsCard, Button, Card, OrderDetailView,")
p.replace_once(W, "import { useApis, useOrderDetail, useOrderPhotos }", "import { useApis, useOrderAddress, useOrderDetail, useOrderPhotos }")
after(W, "  const { photos, reload: reloadPhotos } = useOrderPhotos(id);\n", "  const withAddress = detail !== null && showsAddress(detail.order);\n  const address = useOrderAddress(id, withAddress);\n", 'useOrderAddress(id')
before(W, "      <AssignOrder order={order}", "      {withAddress ? <AddressDetailsCard details={address.details} error={address.error} /> : null}\n", '<AddressDetailsCard')
D = 'apps/driver/app/orders/[id].tsx'
p.replace_once(D, "import { driverActions, photoKinds, photoLabel, type OrderAction } from '@lelelolo/types';", "import { driverActions, photoKinds, photoLabel, showsAddress, type OrderAction } from '@lelelolo/types';")
p.replace_once(D, "import { Button, Card, CompletionCard,", "import { AddressDetailsCard, Button, Card, CompletionCard,")
p.replace_once(D, "import { useApis, useOrderDetail, useOrderPhotos }", "import { useApis, useOrderAddress, useOrderDetail, useOrderPhotos }")
after(D, "  const { photos, reload: reloadPhotos } = useOrderPhotos(id);\n", "  const withAddress = detail !== null && showsAddress(detail.order);\n  const address = useOrderAddress(id, withAddress);\n", 'useOrderAddress(id')
after(D, "      <JobCustomer orderId={order.id} />\n", "      {withAddress ? <AddressDetailsCard details={address.details} error={address.error} /> : null}\n", '<AddressDetailsCard')

# ===== Docs =====
M = 'docs/MASTER_PLAN.md'
before(M, "| **Shop currency**, **Currencies offered**,", """| **Address details** | Customer app, order screen and order page: the building, floor and a note on a delivery; read by the vendor (Vendor app, order page) and the assigned driver (Driver app, job page) | "Address details" (section 7); approved by the user 2026-12-30; built (migration 0119) |
| **Find a driver**, **Connect Lalamove**, **Lalamove driver**, **Lalamove** (toggle), **Lalamove price**, **Vehicle**, **Cancel driver** | Vendor app: the order button that books an outside driver, the page for the vendor's own Lalamove account, the third Delivery fee choice, the vehicle choice and the button that cancels a booked driver; website, Country settings: the slide toggle per Country | "Hire a platform driver per job" (Release 4) and docs/superpowers/specs/2026-12-30-lalamove-delivery-design.md; approved by the user 2026-12-30; not built yet |
""", '| **Address details** |')
before(M, "- **Control levels: Master, then Franchise, then Vendor; the higher level wins.**", """- **Address details:** on an order that is delivered the customer may write the building, floor and a note (at most 300 letters), when ordering or later on the order page, until the order is On my way. The vendor sees it only after accepting, a driver only while the job is assigned to them; Shop staff, the franchise and the Master do not see it.
""", '- **Address details:** on an order')
before('docs/STATUS.md', "- New look, step 1 to 3 (2026-12-31, patch 329,", """- Address details (2026-12-31, patch 333, migration 0119 NOT yet applied to TEST; the customer order pages, the vendor order page and the Driver app need it): Task 1 of docs/superpowers/plans/2026-12-30-lalamove-delivery.md. The customer writes the building, floor and a note on a delivery, when ordering or on the order page until On my way; the vendor reads it after accepting, the assigned driver in the Driver app. This closes half of the Driver app gap "a driver sees the name but not the place": the map and directions are still step 2. Checked in a browser with the real screens of the Customer, Vendor and Driver apps against a local database with the real access rules (order, save, change, accept, assign, On my way, a failed save, Thai); not on a phone or in the Simulator. The agreement to share the customer's phone number with a Lalamove driver moved to Task 5, because nothing uses it before that. Lalamove Tasks 2 to 8 wait for Lalamove's answer whether one app may book for many shops.
""", 'patch 333, migration 0119')
before('docs/TEST_CHECKLIST.md', "101. [ ] Country button and Country banner (migration 0117 on TEST):", """102. [ ] Address details (migration 0119 on TEST): Customer app, a shop with delivery: choose an item and Deliver to me, write Address details, Place order: the order page shows them and Save changes them. Vendor app: the order shows no Address details before Accept, and shows them after. Driver app: the assigned driver sees them on the job; a driver without the job does not. After On my way the customer can only read them. With I pick it up there is no such field.
""", '102. [ ] Address details')
L = 'docs/superpowers/plans/2026-12-30-lalamove-delivery.md'
before(L, "### Task 2: Country toggle and Connect Lalamove\n", """> **Task 1 is built (2026-12-31, patch 333, migration 0119).** It differs from the text above: the driver screen is in apps/driver; `set_order_address(p_order, p_details)` and `orders.setAddress(orderId, details)` have no sharing argument. The slide toggle that shares the customer's phone and place with an outside driver moves to Task 5, where it is first used, as a column on `order_address`. Empty text removes the details.
> **Before Task 2:** migrations 0113 to 0119 are taken, so the numbers in Tasks 2 to 7 move up. Read Kitchen / BackStore (0113, 0114: ready_at, declined_at, Shop staff) and the Driver app plan (MASTER_PLAN section 14) first: Find a driver is shared with freelance drivers.

""", '**Task 1 is built')
p.replace_n('readme.txt', '0001 to 0118', '0001 to 0119', 2)
after('readme.txt', "  == Unreleased (goes into the next major push) ==\n", """  2026-12-31  Address details (patch 333, migration 0119, not yet applied to TEST): on a delivery the customer writes the building, floor and a note for the driver, when ordering or on the order page until the order is On my way. The vendor sees them after accepting, the assigned driver sees them in the Driver app. First step towards Lalamove (docs/superpowers).
""", 'Address details (patch 333')
p.apply()
