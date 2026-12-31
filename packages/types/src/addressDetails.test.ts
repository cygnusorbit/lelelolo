import { describe, expect, it } from 'vitest';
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
