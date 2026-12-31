import { describe, expect, it, vi } from 'vitest';
import { notificationTarget, startPushTap, type PushTapModule } from './pushTap';

const A = '2a150fdd-d7fd-4fe4-ae5a-45fa2342b89d';
const B = 'e0e78c24-dfaa-4016-a687-0b1ed2e2a475';
const resp = (data: unknown, identifier = 'n1') => ({ notification: { request: { identifier, content: { data } } } });

describe('notificationTarget', () => {
  it('opens the chat for a message, the order for order news, and the request for an offer (customer only)', () => {
    expect(notificationTarget('customer', { conversationId: A, orderId: B })).toBe(`/chat/${A}`);
    expect(notificationTarget('vendor', { orderId: B })).toBe(`/orders/${B}`);
    expect(notificationTarget('customer', { shopId: A, kind: 'promotions' })).toBe(`/order/${A}`);
    expect(notificationTarget('vendor', { shopId: A })).toBeNull();
    expect(notificationTarget('customer', { shopId: '../x' })).toBeNull();
    expect(notificationTarget('customer', { vendorId: A, kind: 'alerts' })).toBe(`/order/${A}`);
    expect(notificationTarget('vendor', { vendorId: A })).toBeNull();
    expect(notificationTarget('customer', { vendorId: `${A}/x` })).toBeNull();
    expect(notificationTarget('customer', { requestId: A })).toBe(`/request/${A}`);
    expect(notificationTarget('vendor', { requestId: A })).toBe('/requests');
    expect(notificationTarget('store', { orderId: B })).toBe('/'); // Kitchen / BackStore has one screen
    expect(notificationTarget('driver', { orderId: B })).toBe(`/orders/${B}`); // the Driver app has only jobs
    expect(notificationTarget('driver', { conversationId: B, requestId: B })).toBeNull();
    expect(notificationTarget('vendor', { requestId: 'x; drop table' })).toBeNull();
    expect(notificationTarget('vendor', { screen: 'team' })).toBe('/team');
    expect(notificationTarget('customer', { screen: 'team' })).toBeNull();
    expect(notificationTarget('vendor', { screen: '../x' })).toBeNull();
  });
  it('ignores anything that is not a plain id, so a forged notification cannot steer the app', () => {
    for (const bad of [{ orderId: '../../sign-in' }, { orderId: `${A}/x` }, { orderId: 5 }, {}, null, 'text', undefined]) expect(notificationTarget('customer', bad)).toBeNull();
  });
});

describe('startPushTap', () => {
  const fake = (last: ReturnType<typeof resp> | null) => {
    let listener: (r: ReturnType<typeof resp>) => void = () => undefined;
    const remove = vi.fn();
    const mod: PushTapModule = { addNotificationResponseReceivedListener: (l) => { listener = l; return { remove }; }, getLastNotificationResponseAsync: async () => last };
    return { mod, emit: (r: ReturnType<typeof resp>) => listener(r), remove };
  };
  it('opens the notification that launched the app, once', async () => {
    const { mod, emit } = fake(resp({ orderId: A }));
    const open = vi.fn();
    await startPushTap('customer', async () => mod, open);
    emit(resp({ orderId: A })); // same notification delivered again
    expect(open).toHaveBeenCalledTimes(1);
    expect(open).toHaveBeenCalledWith(`/orders/${A}`);
  });
  it('opens later taps, skips ones with nothing to open, and stops listening when told', async () => {
    const { mod, emit, remove } = fake(null);
    const open = vi.fn();
    const stop = await startPushTap('vendor', async () => mod, open);
    emit(resp({ conversationId: B }, 'n2'));
    emit(resp({}, 'n3'));
    expect(open.mock.calls).toEqual([[`/chat/${B}`]]);
    stop();
    expect(remove).toHaveBeenCalled();
  });
  it('does nothing when this build has no notification modules', async () => {
    const open = vi.fn();
    const stop = await startPushTap('customer', async () => null, open);
    stop();
    expect(open).not.toHaveBeenCalled();
  });
});
