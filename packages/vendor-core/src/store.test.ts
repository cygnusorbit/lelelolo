import { describe, expect, it } from 'vitest';
import { initialVendorState, isBlankShop, vendorReducer, type ServerShop, type VendorAction, type VendorState } from './store';
import { locationsFor, moveToProducts, OfferDraftSchema } from './shop';
import { openDay } from './schedule';

const offer = OfferDraftSchema.parse({ title: 'Fix tap', priceMinor: 30000, serviceLocation: 'at_customer', paymentMethods: ['cash'] });
const run = (s: VendorState, ...actions: VendorAction[]): VendorState => actions.reduce(vendorReducer, s);
const T0 = 1_000_000;

const complete = (): VendorState => run(initialVendorState(T0),
  { type: 'set_name', name: 'Somchai' }, { type: 'set_category', categoryId: 'c1' }, { type: 'set_photo', uri: 'file://p.jpg' }, { type: 'set_location', lat: 13.75, lng: 100.5 },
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
    const broken = run(approved, { type: 'change_offer', before: offer, offer: { ...offer, active: false } }, { type: 'set_online', online: true, nowMs: T0 });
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
    s = run(s, { type: 'remove_offer', offer });
    expect(s.offers).toHaveLength(0);
    s = run(s, { type: 'set_schedule', schedule: [{ weekday: 2, start: '09:00', end: '12:00' }, { weekday: 2, start: '11:00', end: '14:00' }, { weekday: 2, start: '15:00', end: '14:00' }] });
    expect(s.schedule).toEqual([{ weekday: 2, start: '09:00', end: '14:00' }]);
  });
});

describe('syncing with the server', () => {
  const id1 = '123e4567-e89b-12d3-a456-426614174001';
  const id2 = '123e4567-e89b-12d3-a456-426614174002';
  it('a draft gets its server id, and only that draft', () => {
    const b = { ...offer, title: 'B' };
    const s = run(complete(), { type: 'add_offer', offer: b }, { type: 'change_offer', before: b, offer: { ...b, id: id2 } });
    expect(s.offers.map((o) => [o.title, o.id])).toEqual([['Fix tap', undefined], ['B', id2]]);
  });
  it('takes saved items from the server (changed or removed elsewhere) and keeps drafts not sent yet', () => {
    const start = run(complete(), { type: 'offers_loaded', offers: [{ ...offer, id: id1, title: 'Old name' }, { ...offer, id: id2, title: 'Gone' }] });
    const s = run(start, { type: 'offers_loaded', offers: [{ ...offer, id: id1, title: 'New name' }] });
    expect(s.offers.map((o) => o.title)).toEqual(['New name', 'Fix tap']);
  });
  it('changes and removes a saved item by its id, even when the list was reloaded meanwhile', () => {
    const old = { ...offer, id: id1 };
    const s = run(complete(), { type: 'offers_loaded', offers: [{ ...offer, id: id1 }] }, { type: 'change_offer', before: old, offer: { ...old, title: 'Edited' } });
    expect(s.offers[0]?.title).toBe('Edited');
    expect(run(s, { type: 'remove_offer', offer: old }).offers.map((o) => o.id)).toEqual([undefined]);
  });
  it('Move to Products drops the duration and offers a way to get the product', () => {
    expect(moveToProducts({ ...offer, id: id1, durationMinutes: 60, stock: 4 })).toMatchObject({ id: id1, type: 'product', durationMinutes: undefined, serviceLocation: 'vendor_delivers', stock: 4 });
    expect(moveToProducts({ ...offer, serviceLocation: 'at_vendor' }).serviceLocation).toBe('at_vendor');
    expect(locationsFor.service).not.toContain('vendor_delivers');
  });
  it('an uploaded photo path replaces the need for the local file', () => {
    const s = run(complete(), { type: 'photo_uploaded', path: 'u/p.jpg' });
    expect(s.profilePhotoPath).toBe('u/p.jpg');
    expect(run(s, { type: 'set_photo', uri: 'file://new.jpg' }).profilePhotoPath).toBeNull();
  });
  it('knows when a shop is still blank', () => {
    expect(isBlankShop(initialVendorState(T0))).toBe(true);
    expect(isBlankShop(run(initialVendorState(T0), { type: 'set_name', name: 'x' }))).toBe(false);
  });
  it('adopts the shop saved online, including approval and online state', () => {
    const server: ServerShop = { shopName: 'Saved', categoryId: 'c', profilePhotoPath: 'u/p.jpg', location: { lat: 1, lng: 2 }, offers: [{ ...offer, id: id1 }], schedule: openDay([], 1), approval: 'approved', online: true };
    const s = run(initialVendorState(T0), { type: 'adopt_server', shop: server });
    expect(s).toMatchObject({ shopName: 'Saved', approval: 'approved', online: true, profilePhotoUri: null });
    expect(run(initialVendorState(T0), { type: 'adopt_server', shop: { ...server, approval: 'pending' } }).online).toBe(false);
  });
  it('follows the server decision: approval turns on, rejection forces offline', () => {
    const s = run(complete(), { type: 'submit_for_approval' }, { type: 'server_status', approval: 'approved', online: false });
    expect(s).toMatchObject({ approval: 'approved', online: false });
    expect(run(s, { type: 'server_status', approval: 'approved', online: true }).online).toBe(true);
    expect(run(s, { type: 'server_status', approval: 'rejected', online: true })).toMatchObject({ approval: 'rejected', online: false });
  });
});
