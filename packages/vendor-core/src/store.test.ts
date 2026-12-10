import { describe, expect, it } from 'vitest';
import { initialVendorState, vendorReducer, type VendorAction, type VendorState } from './store';
import { OfferDraftSchema } from './shop';
import { openDay } from './schedule';

const offer = OfferDraftSchema.parse({ title: 'Fix tap', priceMinor: 30000, serviceLocation: 'at_customer', paymentMethods: ['cash'] });
const run = (s: VendorState, ...actions: VendorAction[]): VendorState => actions.reduce(vendorReducer, s);
const T0 = 1_000_000;

const complete = (): VendorState => run(initialVendorState(T0),
  { type: 'set_name', name: 'Somchai' }, { type: 'set_category', categoryId: 'c1' }, { type: 'set_photo', uri: 'file://p.jpg' },
  { type: 'add_offer', offer }, { type: 'set_schedule', schedule: openDay([], 1) });

describe('vendor flow', () => {
  it('cannot be sent for approval while incomplete', () => {
    const s = run(initialVendorState(T0), { type: 'submit_for_approval' });
    expect(s.approval).toBe('draft');
    expect(s.notice).toMatch(/Finish your shop/);
  });
  it('a complete shop goes draft -> pending, and resubmitting does nothing', () => {
    const s = run(complete(), { type: 'submit_for_approval' });
    expect(s.approval).toBe('pending');
    expect(run(s, { type: 'submit_for_approval' })).toEqual(s);
  });
  it('cannot go online before approval, with a clear reason', () => {
    const s = run(complete(), { type: 'set_online', online: true, nowMs: T0 });
    expect(s.online).toBe(false);
    expect(s.notice).toBe('Send your shop for approval first');
    const pending = run(complete(), { type: 'submit_for_approval' }, { type: 'set_online', online: true, nowMs: T0 });
    expect(pending.online).toBe(false);
    expect(pending.notice).toBe('Waiting for approval');
  });
  it('goes online once approved and is hidden again if it loses readiness', () => {
    const approved = run(complete(), { type: 'submit_for_approval' }, { type: 'set_approval', approval: 'approved' });
    const on = run(approved, { type: 'set_online', online: true, nowMs: T0 });
    expect(on.online).toBe(true);
    const broken = run(approved, { type: 'toggle_offer', index: 0 }, { type: 'set_online', online: true, nowMs: T0 });
    expect(broken.online).toBe(false);
    expect(broken.notice).toBe('Add at least one service or product');
  });
  it('loses online status when approval is withdrawn', () => {
    const on = run(complete(), { type: 'set_approval', approval: 'approved' }, { type: 'set_online', online: true, nowMs: T0 });
    expect(run(on, { type: 'set_approval', approval: 'rejected' }).online).toBe(false);
  });
  it('auto-offline after inactivity; a heartbeat resets the clock', () => {
    const on = run(complete(), { type: 'set_approval', approval: 'approved' }, { type: 'set_online', online: true, nowMs: T0 });
    const min = 60_000;
    expect(run(on, { type: 'check_inactivity', nowMs: T0 + 29 * min, limitMinutes: 30 }).online).toBe(true);
    expect(run(on, { type: 'check_inactivity', nowMs: T0 + 30 * min, limitMinutes: 30 }).online).toBe(false);
    expect(run(on, { type: 'heartbeat', nowMs: T0 + 25 * min }, { type: 'check_inactivity', nowMs: T0 + 50 * min, limitMinutes: 30 }).online).toBe(true);
  });
  it('offline vendors ignore heartbeats and inactivity checks', () => {
    const s = complete();
    expect(run(s, { type: 'heartbeat', nowMs: T0 + 5 })).toEqual(s);
    expect(run(s, { type: 'check_inactivity', nowMs: T0 + 10 ** 9, limitMinutes: 1 })).toEqual(s);
  });
  it('manages offers and normalises the schedule it stores', () => {
    let s = complete();
    s = run(s, { type: 'remove_offer', index: 0 });
    expect(s.offers).toHaveLength(0);
    s = run(s, { type: 'set_schedule', schedule: [{ weekday: 2, start: '09:00', end: '12:00' }, { weekday: 2, start: '11:00', end: '14:00' }, { weekday: 2, start: '15:00', end: '14:00' }] });
    expect(s.schedule).toEqual([{ weekday: 2, start: '09:00', end: '14:00' }]);
  });
});
