import { describe, expect, it, vi } from 'vitest';
import { createAnalytics, randomDistinctId, safeProps } from './analytics';

const make = (key: string | null) => {
  const send = vi.fn().mockResolvedValue(undefined);
  return { send, a: createAnalytics({ key, host: 'https://eu.i.posthog.com/', distinctId: () => 'anon1', send, now: () => new Date('2026-12-12T00:00:00Z') }) };
};

describe('analytics', () => {
  it('sends nothing until the person agrees', () => {
    const { a, send } = make('phc_key');
    a.track('request_now');
    expect(send).not.toHaveBeenCalled();
    expect(a.isOn()).toBe(false);
  });
  it('sends nothing without a key, even after consent', () => {
    for (const key of [null, '', '  ']) {
      const { a, send } = make(key);
      a.setConsent(true);
      a.track('order_placed');
      expect(send).not.toHaveBeenCalled();
    }
  });
  it('sends an anonymous event once the key is set and the person agreed', () => {
    const { a, send } = make('phc_key');
    a.setConsent(true);
    a.track('order_placed', { app: 'customer', payment: 'cash' });
    expect(send).toHaveBeenCalledTimes(1);
    const [url, body] = send.mock.calls[0] as [string, string];
    expect(url).toBe('https://eu.i.posthog.com/capture/');
    expect(JSON.parse(body)).toEqual({ api_key: 'phc_key', event: 'order_placed', distinct_id: 'anon1', timestamp: '2026-12-12T00:00:00.000Z', properties: { app: 'customer', payment: 'cash', $process_person_profile: false } });
  });
  it('stops again when the person withdraws', () => {
    const { a, send } = make('phc_key');
    a.setConsent(true); a.setConsent(false);
    a.track('sign_in');
    expect(send).not.toHaveBeenCalled();
  });
  it('drops anything that could be personal', () => {
    expect(safeProps({ phone: '081', userEmail: 'a@b.c', message: 'hi', lat: 1, shopName: 'x', app: 'vendor', count: 3, flag: true, long: 'x'.repeat(41), obj: {} })).toEqual({ app: 'vendor', count: 3, flag: true });
    expect(safeProps(undefined)).toEqual({});
  });
  it('never throws when sending fails', async () => {
    const send = vi.fn().mockRejectedValue(new Error('offline'));
    const a = createAnalytics({ key: 'k', host: 'https://h', distinctId: () => 'x', send });
    a.setConsent(true);
    expect(() => a.track('sign_in')).not.toThrow();
    await Promise.resolve();
  });
  it('makes a 32 character id', () => {
    expect(randomDistinctId()).toMatch(/^[0-9a-f]{32}$/);
  });
});
