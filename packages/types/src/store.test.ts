import { describe, expect, it } from 'vitest';
import { orderStatusText, toOrderView, OrderRowSchema } from './orderView';
import { isListOpen, minutesSince, storeListOf, StoreBoardRowSchema, toStoreBoard } from './store';
import { showsCodeAtCounter } from './trust';

const id = '11111111-1111-4111-8111-111111111111';
const row = (over: Record<string, unknown>) => toOrderView(OrderRowSchema.parse({
  id, vendor_id: id, customer_id: id, status: 'accepted', locked_price_minor: 100, currency: 'THB', approved_extras_minor: 0, payment_method: 'cash',
  booked_start: null, booked_end: null, proof_photo_count: 0, created_at: '2026-12-30T10:00:00Z', ...over,
}));

describe('Kitchen / BackStore lists', () => {
  it('moves an order from New to On my way; a pickup stays in Ready until it is handed over', () => {
    const at = (status: Parameters<typeof storeListOf>[0]['status'], ready: boolean, fulfilment: 'pickup' | 'delivery') => storeListOf({ status, ready, fulfilment });
    expect([at('requested', false, 'delivery'), at('accepted', false, 'delivery'), at('accepted', true, 'delivery'), at('on_the_way', true, 'delivery'), at('arrived', false, 'delivery')])
      .toEqual(['new', 'preparing', 'ready', 'on_my_way', 'on_my_way']);
    expect(at('cancelled', false, 'pickup')).toBe('declined');
    expect([at('accepted', true, 'pickup'), at('started', true, 'pickup')]).toEqual(['ready', 'ready']);
  });

  it('numbers the orders that are not Ready yet, oldest first, and closes the gap when one is Ready', () => {
    const order = (n: number, minute: number, over: Record<string, unknown> = {}) => ({ id: id.slice(0, -1) + n, status: 'accepted', created_at: `2026-12-30T10:0${minute}:00Z`, ready_at: null, fulfilment: 'pickup', driver_id: null, collect_minor: null, currency: 'THB', items: [], ...over });
    const queue = (orders: unknown[]) => toStoreBoard(StoreBoardRowSchema.parse({ shop_name: 'Noodle House', kitchen: true, is_vendor: false, drivers: [], orders }))!.orders.map((o) => [Number(o.id.slice(-1)), o.queue]);
    expect(queue([order(3, 5, { status: 'requested' }), order(1, 1), order(2, 2)])).toEqual([[1, 1], [2, 2], [3, 3]]);
    expect(queue([order(1, 1, { ready_at: '2026-12-30T10:09:00Z' }), order(2, 2), order(3, 5, { status: 'requested' })])).toEqual([[1, null], [2, 1], [3, 2]]);
    expect(queue([order(1, 1, { status: 'cancelled', declined_at: '2026-12-30T10:09:00Z' }), order(2, 2, { status: 'on_the_way', fulfilment: 'delivery' }), order(3, 5)])).toEqual([[1, null], [2, null], [3, 1]]);
    expect(queue([order(2, 1), order(1, 1)])).toEqual(queue([order(1, 1), order(2, 1)])); // placed at the same moment: always the same order
  });

  it('a list is open while it has orders; Declined is closed until tapped; a tap wins until something changes', () => {
    expect([isListOpen('new', []), isListOpen('new', ['a']), isListOpen('declined', []), isListOpen('declined', ['a'])]).toEqual([false, true, false, false]);
    const closed = { open: false, ids: ['a', 'b'] };
    expect(isListOpen('new', ['a', 'b'], closed)).toBe(false);
    expect(isListOpen('new', ['b'], closed)).toBe(false); // one left the list
    expect(isListOpen('new', ['b', 'c'], closed)).toBe(true); // another order arrived, also when the number stays the same
    expect(isListOpen('ready', [], { open: true, ids: [] })).toBe(true); // an empty list opened by hand
    expect(isListOpen('ready', ['a'], { open: false, ids: [] })).toBe(true); // closed while empty, then an order came
    expect(isListOpen('ready', [], { open: true, ids: ['a'] })).toBe(false); // it became empty
    expect(isListOpen('declined', ['a', 'b'], { open: true, ids: ['a'] })).toBe(true);
    expect(isListOpen('declined', ['a', 'b'], { open: false, ids: ['a'] })).toBe(false); // a declined order never opens it
  });

  it('reads the answer of the database, and null means no shop', () => {
    expect(toStoreBoard(StoreBoardRowSchema.parse(null))).toBeNull();
    const board = toStoreBoard(StoreBoardRowSchema.parse({
      shop_name: 'Noodle House', kitchen: true, is_vendor: false, drivers: [{ driver_id: id, name: null, phone: '+66811111111', open_jobs: 2 }],
      orders: [{ id, status: 'requested', created_at: '2026-12-30T10:00:00Z', ready_at: null, fulfilment: 'pickup', driver_id: null, collect_minor: 24000, currency: 'THB', items: [{ title: 'Noodles', quantity: 2, choices: ['Large', 'Egg'] }] }],
    }))!;
    expect(board).toMatchObject({ shopName: 'Noodle House', kitchen: true, isVendor: false, drivers: [{ openJobs: 2 }], orders: [{ list: 'new', collectMinor: 24000, items: [{ choices: 'Large, Egg' }] }] });
    expect(minutesSince(board.orders[0]!.createdAtMs, Date.parse('2026-12-30T10:07:59Z'))).toBe(7);
    expect(minutesSince(board.orders[0]!.createdAtMs, Date.parse('2026-12-30T09:59:00Z'))).toBe(0);
  });
});

describe('Ready for the customer', () => {
  it('an accepted order marked Ready says Ready, and only a pickup shows the code at the counter', () => {
    const waiting = row({ fulfilment: 'pickup' });
    const pickup = row({ fulfilment: 'pickup', ready_at: '2026-12-30T10:10:00Z' });
    const delivery = row({ fulfilment: 'delivery', ready_at: '2026-12-30T10:10:00Z' });
    expect([waiting, pickup].map(orderStatusText)).toEqual(['Accepted', 'Ready']);
    expect([waiting, pickup, delivery].map(showsCodeAtCounter)).toEqual([false, true, false]);
    expect(orderStatusText(row({ status: 'done', ready_at: '2026-12-30T10:10:00Z' }))).toBe('Done');
    expect(row({})).toMatchObject({ ready: false, fulfilment: null }); // a row from an older database
  });
});
