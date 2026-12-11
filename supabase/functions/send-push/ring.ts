// What makes a Request now push ring (used by index.ts). Kept apart so it can be read and tested on its own.
// A request push gets high priority and the "requests" notification channel on Android (the vendor app creates it with its own sound and vibration),
// and a time to live that ends when the request does: a phone that was offline then does not ring for a request nobody can answer any more.
export type RingOptions = { priority?: 'high'; channelId?: 'requests'; ttl?: number };

export const ringOptions = (data: Record<string, unknown> | undefined, nowMs: number = Date.now()): RingOptions => {
  if (data?.['kind'] !== 'request_now') return {};
  const expiresAtMs = Number(data['expiresAtMs']);
  const ttl = Number.isFinite(expiresAtMs) ? Math.max(1, Math.floor((expiresAtMs - nowMs) / 1000)) : 60;
  return { priority: 'high', channelId: 'requests', ttl };
};
