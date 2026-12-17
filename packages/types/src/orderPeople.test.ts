import { describe, expect, it } from 'vitest';
import { OrderPeopleRowSchema, toOrderPeopleView } from './orderPeople';

describe('order people', () => {
  it('maps a driver and a customer name', () => {
    const row = OrderPeopleRowSchema.parse({ driver: { id: '00000000-0000-0000-0000-000000000001', name: 'Noi' }, customer: { name: 'Som' } });
    expect(toOrderPeopleView(row)).toEqual({ driver: { id: '00000000-0000-0000-0000-000000000001', name: 'Noi' }, customerName: 'Som' });
  });
  it('maps nobody', () => {
    expect(toOrderPeopleView(OrderPeopleRowSchema.parse({ driver: null, customer: null }))).toEqual({ driver: null, customerName: null });
  });
  it('rejects a driver without an id', () => {
    expect(OrderPeopleRowSchema.safeParse({ driver: { name: 'x' }, customer: null }).success).toBe(false);
  });
});
