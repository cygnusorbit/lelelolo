import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

const invite = async (): Promise<{ id: string; token: string }> => {
  const t = (await as<{ t: string }>(db, ID.vendorA, 'select public.create_team_invite() as t'))[0]!.t;
  const id = (await db.query<{ id: string }>(`select id from team_invites where token = '${t}'`)).rows[0]!.id;
  return { id, token: t };
};
const preview = async (token: string) => (await as<{ r: { shop_name: string } | null }>(db, ID.vendorA, `select public.team_invite_preview('${token}') as r`))[0]!.r;

describe('Team invitation preview', () => {
  it('gives the shop name for an open invitation', async () => {
    const { token } = await invite();
    const shop = (await db.query<{ shop_name: string }>(`select shop_name from vendors where id = '${ID.vendorA}'`)).rows[0]!.shop_name;
    expect(await preview(token)).toEqual({ shop_name: shop });
  });
  it('gives null for a wrong code, a cancelled invitation and an expired one', async () => {
    expect(await preview('0123456789abcdef')).toBeNull();
    const a = await invite();
    await as(db, ID.vendorA, `select public.revoke_team_invite('${a.id}')`);
    expect(await preview(a.token)).toBeNull();
    const b = await invite();
    await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`);
    await db.exec(`update team_invites set expires_at = now() - interval '1 minute' where id = '${b.id}'`);
    expect(await preview(b.token)).toBeNull();
  });
  it('can be called before signing in', async () => {
    const r = await db.query<{ ok: boolean }>(`select has_function_privilege('anon', 'public.team_invite_preview(text)', 'execute') as ok`);
    expect(r.rows[0]!.ok).toBe(true);
  });
});
