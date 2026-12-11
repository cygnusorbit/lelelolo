import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

describe('function search paths', () => {
  it('every function we created in app and public pins its search_path', async () => {
    const { rows } = await db.query<{ name: string }>(`
      select n.nspname || '.' || p.proname as name from pg_proc p join pg_namespace n on n.oid = p.pronamespace
      where n.nspname in ('app', 'public') and p.prokind = 'f' and (p.proconfig is null or not exists (select 1 from unnest(p.proconfig) c where c like 'search_path=%'))
      order by 1`);
    expect(rows.map((r) => r.name)).toEqual([]);
  });
  it('the order rule trigger still runs with its pinned search_path (a customer cannot change a locked price)', async () => {
    expect(await errorOf(db, ID.custA, `update orders set locked_price_minor = 1 where id = '${ID.orderA}'`)).toContain('price is locked');
  });
});

describe('push token functions', () => {
  it('the anonymous role has no execute right on them', async () => {
    const { rows } = await db.query<{ ok: boolean }>(`select has_function_privilege('anon', 'public.register_push_token(text,text,text,text)', 'execute') as ok union all select has_function_privilege('anon', 'public.unregister_push_token(text)', 'execute')`);
    expect(rows.map((r) => r.ok)).toEqual([false, false]);
  });
});
