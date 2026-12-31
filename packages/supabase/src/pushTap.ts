import { useEffect } from 'react';
import type { PushApp } from './push';

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const idOf = (value: unknown): string | null => (typeof value === 'string' && UUID.test(value) ? value : null);

/**
 * Which screen a tapped notification opens, from the data the server queued with it. A message opens its chat, a request offer opens the request
 * (for a vendor, a request that rang opens the Jobs tab where it can be answered), anything about an order opens the order. Only well-formed ids are accepted, so a forged notification cannot send the app to an odd address.
 * Returns null when the data names nothing we can open (the app then just stays where it is).
 */
export const notificationTarget = (app: PushApp, data: unknown): string | null => {
  if (typeof data !== 'object' || data === null) return null;
  if (app === 'store') return '/'; // Kitchen / BackStore has one screen: its order lists
  const d = data as Record<string, unknown>;
  if (app === 'driver') { const job = idOf(d['orderId']); return job ? `/orders/${job}` : null; } // a driver has only jobs
  const conversation = idOf(d['conversationId']);
  if (conversation) return `/chat/${conversation}`;
  const order = idOf(d['orderId']);
  if (order) return `/orders/${order}`;
  const shop = idOf(d['shopId']);
  if (shop) return app === 'customer' ? `/order/${shop}` : null; // a rebook reminder opens the shop's order screen on the customer's phone
  const vendor = idOf(d['vendorId']);
  if (vendor) return app === 'customer' ? `/order/${vendor}` : null; // "a shop you follow" and "a new vendor near you" alerts open that shop
  if (d['screen'] === 'team' && app === 'vendor') return '/team'; // "a driver joined your Team"
  const request = idOf(d['requestId']);
  if (!request) return null;
  return app === 'customer' ? `/request/${request}` : '/requests';
};

type TapResponse = { notification: { request: { identifier?: string; content: { data?: unknown } } } };
/** The part of expo-notifications this code uses. The apps pass the real module; tests pass a stand-in. */
export type PushTapModule = {
  addNotificationResponseReceivedListener: (listener: (response: TapResponse) => void) => { remove: () => void };
  getLastNotificationResponseAsync: () => Promise<TapResponse | null>;
};
export type LoadPushTap = () => Promise<PushTapModule | null>;

/**
 * Opens the right screen when a notification is tapped: both a tap while the app is running and the tap that launched it from closed.
 * Each notification is opened once. Returns a function that stops listening.
 */
export const startPushTap = async (app: PushApp, loadModule: LoadPushTap, open: (path: string) => void): Promise<() => void> => {
  const module = await loadModule();
  if (!module) return () => undefined;
  const seen = new Set<string>();
  const handle = (response: TapResponse | null): void => {
    if (!response) return;
    const id = response.notification.request.identifier;
    if (id) { if (seen.has(id)) return; seen.add(id); }
    const path = notificationTarget(app, response.notification.request.content.data);
    if (path) open(path);
  };
  const subscription = module.addNotificationResponseReceivedListener(handle);
  handle(await module.getLastNotificationResponseAsync());
  return () => subscription.remove();
};

/** Call once inside the sign-in provider. Starts listening after sign-in and stops on sign-out. */
export const usePushTap = (userId: string | null, app: PushApp, loadModule: LoadPushTap, open: (path: string) => void): void => {
  useEffect(() => {
    if (!userId) return;
    let stop: (() => void) | null = null;
    let cancelled = false;
    startPushTap(app, loadModule, open)
      .then((stopFn) => { if (cancelled) stopFn(); else stop = stopFn; })
      .catch((error: unknown) => console.warn('[push] tap listener failed', error));
    return () => { cancelled = true; stop?.(); };
  }, [userId, app, loadModule, open]);
};
