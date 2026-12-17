import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const ranks = async () => (await as<{ r: { id: string; sponsored: boolean }[] }>(db, ID.custA, 'select public.search_ranks() as r'))[0]!.r;
beforeEach(async () => { db = await makeDb(); });

describe('sponsored vendors', () => {
  it('the master sponsors for a period; only live ones carry the flag', async () => {
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA}', null, null)`)).toBeNull();
    expect((await ranks()).find((x) => x.id === ID.vendorA)!.sponsored).toBe(true);
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA2}', now() + interval '2 days', now() + interval '5 days')`)).toBeNull();
    expect((await ranks()).find((x) => x.id === ID.vendorA2)!.sponsored).toBe(false); // starts later
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA}', now() - interval '3 days', now() - interval '1 day')`)).toBeNull();
    expect((await ranks()).find((x) => x.id === ID.vendorA)!.sponsored).toBe(false); // already over
  });
  it('only the master, only real vendors, a sane period and the live limit', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.set_sponsored('${ID.vendorA}', null, null)`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorB}', null, null)`)).toContain('vendor not found');
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA}', now(), now() - interval '1 day')`)).toContain('end must be after');
    expect(await errorOf(db, ID.master, `select public.set_max_sponsored(1)`)).toBeNull();
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA}', null, null)`)).toBeNull();
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA2}', null, null)`)).toContain('sponsored limit reached');
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA}', null, now() + interval '9 days')`)).toBeNull(); // changing the live one is fine
  });
  it('a Country entry shows only to customers in that Country', async () => {
    const th = (await db.query<{ id: string }>(`select id from countries where code = 'TH'`)).rows[0]!.id;
    await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false); insert into countries (code, name_en, name_th, currency, default_language, time_zone, phone_code, date_format, distance_unit) values ('VN', 'Vietnam', 'เวียดนาม', 'VND', 'en', 'Asia/Ho_Chi_Minh', '+84', 'dmy', 'km'); update franchises set country_id = '${th}' where id = '${ID.fA}'`);
    const vn = (await db.query<{ id: string }>(`select id from countries where code = 'VN'`)).rows[0]!.id;
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA}', null, null, '${vn}')`)).toBeNull();
    expect((await ranks()).some((x) => x.sponsored)).toBe(false); // custA is in Thailand
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA}', null, null, '${th}')`)).toBeNull();
    expect((await ranks()).some((x) => x.sponsored)).toBe(true);
    expect((await as<{ country_name: string }>(db, ID.master, `select country_name from public.sponsored_list()`))[0]!.country_name).toBe('Thailand');
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA}', null, null, null)`)).toBeNull();
    expect((await ranks()).some((x) => x.sponsored)).toBe(true); // everywhere
    expect(await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA}', null, null, gen_random_uuid())`)).toContain('country not found');
  });
  it('removing works, is logged and customers cannot read the list', async () => {
    await errorOf(db, ID.master, `select public.set_sponsored('${ID.vendorA}', null, null)`);
    expect(await errorOf(db, ID.custA, `select * from public.sponsored_list()`)).toContain('only the master');
    expect((await as<{ live: boolean }>(db, ID.master, `select * from public.sponsored_list()`))[0]!.live).toBe(true);
    expect(await errorOf(db, ID.master, `select public.remove_sponsored('${ID.vendorA}')`)).toBeNull();
    expect((await ranks()).some((x) => x.sponsored)).toBe(false);
    const log = await as<{ action: string }>(db, ID.master, `select action from ranking_log`);
    expect(log.map((l) => l.action).sort()).toEqual(['sponsor', 'unsponsor']);
    expect(await as(db, ID.custA, `select * from sponsored_vendors`)).toEqual([]);
  });
});
