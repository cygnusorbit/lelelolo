import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });
const TOKEN = 'ExponentPushToken[abc123]';

describe('push tokens', () => {
  it('a signed-in user registers a token and reads only their own', async () => {
    await as(db, ID.custA, `select public.register_push_token('${TOKEN}', 'ios', 'customer')`);
    expect(await as(db, ID.custA, 'select token, app from device_push_tokens')).toEqual([{ token: TOKEN, app: 'customer' }]);
    expect(await as(db, ID.vendorA, 'select token from device_push_tokens')).toHaveLength(0);
  });
  it('rejects anonymous callers, junk tokens and direct table writes', async () => {
    expect(await errorOf(db, 'anon', `select public.register_push_token('${TOKEN}', 'ios', 'customer')`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `select public.register_push_token('not-a-token', 'ios', 'customer')`)).toContain('not an Expo push token');
    expect(await errorOf(db, ID.custA, `select public.register_push_token('${TOKEN}', 'web', 'customer')`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `insert into device_push_tokens (user_id, token, platform, app) values ('${ID.custA}', '${TOKEN}', 'ios', 'customer')`)).not.toBeNull();
  });
  it('a token moves to whoever signed in last on that device, and only the owner can remove it', async () => {
    await as(db, ID.custA, `select public.register_push_token('${TOKEN}', 'ios', 'customer')`);
    await as(db, ID.vendorA, `select public.register_push_token('${TOKEN}', 'ios', 'vendor')`);
    expect(await as(db, ID.custA, 'select token from device_push_tokens')).toHaveLength(0);
    expect(await as(db, ID.vendorA, 'select app from device_push_tokens')).toEqual([{ app: 'vendor' }]);
    await as(db, ID.custA, `select public.unregister_push_token('${TOKEN}')`);
    expect(await as(db, ID.vendorA, 'select token from device_push_tokens')).toHaveLength(1);
    await as(db, ID.vendorA, `select public.unregister_push_token('${TOKEN}')`);
    expect(await as(db, ID.vendorA, 'select token from device_push_tokens')).toHaveLength(0);
  });
});
