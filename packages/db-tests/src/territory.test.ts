import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const rows = async <T,>(sql: string): Promise<T[]> => (await db.query<T>(sql)).rows;
const square = (lat: number, lng: number, size: number) => JSON.stringify([[lat, lng], [lat, lng + size], [lat + size, lng + size], [lat + size, lng]]);
// Bangkok-ish square for franchise A, Chiang Mai-ish square for franchise B.
const BKK = square(13.5, 100.3, 0.5);
const CNX = square(18.5, 98.8, 0.4);
const setTerritory = (who: string, franchise: string, ring: string | null) =>
  errorOf(db, who, `select public.set_franchise_territory('${franchise}', ${ring === null ? 'null' : `'${ring}'::jsonb`})`);
const territoryOf = async (franchise: string) => (await rows<{ territory: unknown }>(`select territory from franchises where id = '${franchise}'`))[0]?.territory;
const franchiseOf = async (user: string) => (await rows<{ franchise_id: string }>(`select franchise_id from profiles where id = '${user}'`))[0]?.franchise_id;

beforeEach(async () => { db = await makeDb(); });

describe('territory', () => {
  it('only the Master can set or clear it', async () => {
    for (const who of [ID.staffA, ID.vendorA, ID.custA]) expect(await setTerritory(who, ID.fA, BKK)).toMatch(/not allowed/);
    expect(await setTerritory('anon', ID.fA, BKK)).not.toBeNull();
    expect(await setTerritory(ID.master, ID.fA, BKK)).toBeNull();
    expect(await territoryOf(ID.fA)).toHaveLength(4);
    expect(await setTerritory(ID.master, ID.fA, null)).toBeNull();
    expect(await territoryOf(ID.fA)).toBeNull();
    expect(await setTerritory(ID.master, '00000000-0000-0000-0000-0000000000ff', BKK)).toMatch(/franchise not found/);
  });
  it('nobody can write the column directly', async () => {
    await su(`select set_config('request.jwt.claim.sub', '', false)`);
    for (const who of [ID.staffA, ID.vendorA, ID.custA]) {
      await as(db, who, `update franchises set territory = '${BKK}'::jsonb where id = '${ID.fA}'`).catch(() => undefined);
      expect(await territoryOf(ID.fA)).toBeNull();
    }
  });
  it('drops a closing point that repeats the first', async () => {
    const closed = JSON.stringify([...(JSON.parse(BKK) as number[][]), [13.5, 100.3]]);
    expect(await setTerritory(ID.master, ID.fA, closed)).toBeNull();
    expect(await territoryOf(ID.fA)).toHaveLength(4);
  });
  it.each([
    ['two points', JSON.stringify([[13.5, 100.3], [13.6, 100.4]]), /3 to 200 points/],
    ['a point outside the map', JSON.stringify([[13.5, 100.3], [91, 100.4], [13.6, 100.6]]), /outside the map/],
    ['text instead of numbers', JSON.stringify([[13.5, 100.3], ['a', 100.4], [13.6, 100.6]]), /latitude and a longitude/],
    ['a point with three numbers', JSON.stringify([[13.5, 100.3, 1], [13.5, 100.4], [13.6, 100.6]]), /latitude and a longitude/],
    ['the same point twice in a row', JSON.stringify([[13.5, 100.3], [13.5, 100.3], [13.6, 100.6], [13.7, 100.3]]), /same/],
    ['points on a line', JSON.stringify([[13.5, 100.3], [13.6, 100.4], [13.7, 100.5]]), /too small/],
    ['a bow tie', JSON.stringify([[13.5, 100.3], [13.7, 100.5], [13.7, 100.3], [13.5, 100.6]]), /crosses itself/],
  ])('refuses %s', async (_name, ring, message) => {
    expect(await setTerritory(ID.master, ID.fA, ring)).toMatch(message);
    expect(await territoryOf(ID.fA)).toBeNull();
  });
  it('refuses a territory that is not a list', async () => {
    expect(await errorOf(db, ID.master, `select public.set_franchise_territory('${ID.fA}', '{"a":1}'::jsonb)`)).toMatch(/list of points/);
  });
  it('refuses an overlap, names the other franchise, and allows a shared border', async () => {
    await setTerritory(ID.master, ID.fA, BKK);
    expect(await setTerritory(ID.master, ID.fB, square(13.7, 100.5, 0.5))).toMatch(/overlaps the territory of Franchise A/); // corner overlap
    expect(await setTerritory(ID.master, ID.fB, square(13.6, 100.4, 0.1))).toMatch(/overlaps/); // fully inside
    expect(await setTerritory(ID.master, ID.fB, BKK)).toMatch(/overlaps/); // the same shape
    expect(await setTerritory(ID.master, ID.fB, square(13.0, 99.8, 1.2))).toMatch(/overlaps/); // fully around
    expect(await setTerritory(ID.master, ID.fB, square(13.5, 100.8, 0.5))).toBeNull(); // shares the east border
    expect(await setTerritory(ID.master, ID.fA, BKK)).toBeNull(); // the same franchise may be saved again
  });
});

describe('routing customers', () => {
  beforeEach(async () => {
    await setTerritory(ID.master, ID.fA, BKK);
    await setTerritory(ID.master, ID.fB, CNX);
  });
  const route = (who: string, lat: number, lng: number) => as<{ route_me: Record<string, unknown> }>(db, who, `select public.route_me(${lat}, ${lng})`).then((r) => r[0]?.route_me);
  it('moves a customer to the franchise that covers the position', async () => {
    expect(await route(ID.custA2, 18.7, 99.0)).toEqual({ changed: true, blocked: false, outside: false, franchise_id: ID.fB });
    expect(await franchiseOf(ID.custA2)).toBe(ID.fB);
    expect(await route(ID.custA2, 18.7, 99.0)).toMatchObject({ changed: false });
    expect(await route(ID.custA2, 13.75, 100.5)).toMatchObject({ changed: true, franchise_id: ID.fA });
  });
  it('leaves a customer outside every territory where they are', async () => {
    expect(await route(ID.custA2, 40, 10)).toEqual({ changed: false, blocked: false, outside: true, franchise_id: ID.fA });
    expect(await franchiseOf(ID.custA2)).toBe(ID.fA);
  });
  it('does not move a customer with an active order or an open request', async () => {
    expect(await route(ID.custA, 18.7, 99.0)).toMatchObject({ changed: false, blocked: true }); // the seed order is still waiting
    expect(await franchiseOf(ID.custA)).toBe(ID.fA);
    await as(db, ID.custA2, `select public.create_request('00000000-0000-4000-8000-000000000101', '', null, 'cash', 13.75, 100.5)`);
    expect(await route(ID.custA2, 18.7, 99.0)).toMatchObject({ changed: false, blocked: true });
  });
  it('does not move providers, staff or the Master by position', async () => {
    for (const who of [ID.vendorA, ID.staffA, ID.master]) {
      const before = await franchiseOf(who);
      expect(await route(who, 18.7, 99.0)).toMatchObject({ changed: false });
      expect(await franchiseOf(who)).toBe(before);
    }
  });
  it('checks the position and the caller, and stores no position', async () => {
    expect(await errorOf(db, ID.custA2, 'select public.route_me(91, 100)')).toMatch(/invalid location/);
    expect(await errorOf(db, ID.custA2, 'select public.route_me(null, 100)')).toMatch(/invalid location/);
    expect(await errorOf(db, 'anon', 'select public.route_me(13.7, 100.5)')).not.toBeNull();
    const profile = (await rows<Record<string, unknown>>(`select * from profiles where id = '${ID.custA2}'`))[0] ?? {};
    expect(Object.keys(profile).filter((k) => /lat|lng|location/.test(k))).toEqual([]);
  });
});

describe('routing providers', () => {
  const NEW = '00000000-0000-0000-0000-0000000000c9';
  beforeEach(async () => {
    await setTerritory(ID.master, ID.fA, BKK);
    await setTerritory(ID.master, ID.fB, CNX);
    await su(`insert into profiles (id, role, franchise_id, display_name, phone) values ('${NEW}', 'vendor', '${ID.fA}', 'New', '+669');
      insert into vendors (id, franchise_id, shop_name, category_id, approved, published, online) values ('${NEW}', '${ID.fA}', 'New shop', '${ID.cat}', false, false, false);
      insert into offers (franchise_id, vendor_id, category_id, title, price_minor) values ('${ID.fA}', '${NEW}', '${ID.cat}', 'Fix tap', 30000);`);
  });
  const vendorFranchise = async (id: string) => (await rows<{ franchise_id: string }>(`select franchise_id from vendors where id = '${id}'`))[0]?.franchise_id;
  it('moves a new shop, its offers and its owner when the shop location is saved', async () => {
    expect(await errorOf(db, NEW, `update vendors set lat = 18.7, lng = 99.0 where id = '${NEW}'`)).toBeNull();
    expect(await vendorFranchise(NEW)).toBe(ID.fB);
    expect(await franchiseOf(NEW)).toBe(ID.fB);
    expect(await rows(`select 1 from offers where vendor_id = '${NEW}' and franchise_id = '${ID.fB}'`)).toHaveLength(1);
  });
  it('keeps a shop where it is when the location is outside every territory or the same franchise', async () => {
    await su(`update vendors set lat = 40, lng = 10 where id = '${NEW}'`);
    await su(`update vendors set lat = 13.75, lng = 100.5 where id = '${NEW}'`);
    expect(await vendorFranchise(NEW)).toBe(ID.fA);
  });
  it('never moves an approved shop, a shop with history, or a shop the provider tries to move by hand', async () => {
    await su(`update vendors set lat = 18.7, lng = 99.0 where id = '${ID.vendorA}'`);
    expect(await vendorFranchise(ID.vendorA)).toBe(ID.fA);
    await su(`insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor) values ('${ID.fA}', '${ID.custA2}', '${NEW}', 1000)`);
    await su(`update vendors set lat = 18.7, lng = 99.0 where id = '${NEW}'`);
    expect(await vendorFranchise(NEW)).toBe(ID.fA);
    expect(await errorOf(db, NEW, `update vendors set franchise_id = '${ID.fB}' where id = '${NEW}'`)).not.toBeNull();
  });
});

describe('brand', () => {
  const brand = (who: string, franchise: string, name: string | null = 'Sukhumvit Home Pros', line: string | null = '@sukhumvit', en: string | null = 'Join us', th: string | null = 'ร่วมกับเรา') =>
    errorOf(db, who, `select public.set_franchise_brand('${franchise}', ${name === null ? 'null' : `'${name}'`}, ${line === null ? 'null' : `'${line}'`}, ${en === null ? 'null' : `'${en}'`}, ${th === null ? 'null' : `'${th}'`})`);
  const plan = (who: string, franchise: string, p: string, sub: string | null) => errorOf(db, who, `select public.set_franchise_plan('${franchise}', '${p}', ${sub === null ? 'null' : `'${sub}'`})`);
  const getBrand = (who: string) => as<{ franchise_id: string; display_name: string | null; logo_path: string | null; line_handle: string | null }>(db, who, 'select * from public.get_brand()');

  it('only the Master sets the plan and subdomain; the subdomain is checked and unique', async () => {
    for (const who of [ID.staffA, ID.vendorA, ID.custA]) expect(await plan(who, ID.fA, 'white_label', 'sukhumvit')).toMatch(/not allowed/);
    expect(await plan(ID.master, ID.fA, 'white_label', 'Sukhumvit')).toBeNull();
    expect((await rows<{ subdomain: string }>(`select subdomain from franchises where id = '${ID.fA}'`))[0]?.subdomain).toBe('sukhumvit');
    expect(await plan(ID.master, ID.fB, 'white_label', 'sukhumvit')).toMatch(/already used/);
    for (const bad of ['a', 'www', 'Has Space', '-lead', 'trail-', 'x'.repeat(31), 'ünï']) expect(await plan(ID.master, ID.fB, 'standard', bad)).toMatch(/not allowed/);
    expect(await plan(ID.master, ID.fA, 'standard', null)).toBeNull();
    expect((await rows<{ subdomain: string | null }>(`select subdomain from franchises where id = '${ID.fA}'`))[0]?.subdomain).toBeNull();
  });
  it('franchise staff edit their brand only while White-label, and only their own', async () => {
    expect(await brand(ID.staffA, ID.fA)).toMatch(/not allowed/); // Standard
    expect(await brand(ID.master, ID.fA)).toBeNull(); // the Master can always
    await plan(ID.master, ID.fA, 'white_label', null);
    expect(await brand(ID.staffA, ID.fA, 'Sukhumvit Home Pros', '@sukhumvit')).toBeNull();
    const [f] = await rows<{ display_name: string; line_handle: string; invite_template_en: string; invite_template_th: string }>(`select display_name, line_handle, invite_template_en, invite_template_th from franchises where id = '${ID.fA}'`);
    expect(f).toEqual({ display_name: 'Sukhumvit Home Pros', line_handle: 'sukhumvit', invite_template_en: 'Join us', invite_template_th: 'ร่วมกับเรา' });
    for (const who of [ID.vendorA, ID.custA, 'anon']) expect(await brand(who, ID.fA)).not.toBeNull();
    await plan(ID.master, ID.fB, 'white_label', null);
    expect(await brand(ID.staffA, ID.fB)).toMatch(/not allowed/);
  });
  it('checks the brand fields and clears them when empty', async () => {
    await plan(ID.master, ID.fA, 'white_label', null);
    expect(await brand(ID.staffA, ID.fA, 'x'.repeat(61))).toMatch(/too long/);
    expect(await brand(ID.staffA, ID.fA, 'Ok', 'a b')).toMatch(/LINE account looks wrong/);
    expect(await brand(ID.staffA, ID.fA, 'Ok', 'ab')).toMatch(/LINE account looks wrong/);
    expect(await brand(ID.staffA, ID.fA, 'Ok', null, 'x'.repeat(401))).toMatch(/too long/);
    expect(await brand(ID.staffA, ID.fA, '  ', '', '', '')).toBeNull();
    expect((await rows(`select 1 from franchises where id = '${ID.fA}' and display_name is null and line_handle is null and invite_template_en is null`))).toHaveLength(1);
  });
  it('shows the brand to people in a White-label franchise only', async () => {
    expect(await getBrand(ID.custA)).toEqual([]);
    await brand(ID.master, ID.fA);
    expect(await getBrand(ID.custA)).toEqual([]); // still Standard: the platform's brand shows
    await plan(ID.master, ID.fA, 'white_label', null);
    expect(await getBrand(ID.custA)).toEqual([{ franchise_id: ID.fA, display_name: 'Sukhumvit Home Pros', logo_path: null, line_handle: 'sukhumvit' }]);
    expect(await getBrand(ID.vendorA)).toHaveLength(1);
    expect(await getBrand(ID.custB)).toEqual([]);
    expect(await errorOf(db, 'anon', 'select * from public.get_brand()')).not.toBeNull();
  });
  it('the logo path must sit in the franchise folder', async () => {
    await plan(ID.master, ID.fA, 'white_label', null);
    const logo = (who: string, path: string | null) => errorOf(db, who, `select public.set_franchise_logo('${ID.fA}', ${path === null ? 'null' : `'${path}'`})`);
    expect(await logo(ID.staffA, `${ID.fA}/logo.png`)).toBeNull();
    expect((await getBrand(ID.custA))[0]?.logo_path).toBe(`${ID.fA}/logo.png`);
    expect(await logo(ID.staffA, `${ID.fB}/logo.png`)).toMatch(/not allowed/);
    expect(await logo(ID.staffA, `${ID.fA}/../x.png`)).toMatch(/not allowed/);
    expect(await logo(ID.staffA, 'logo.png')).toMatch(/not allowed/);
    expect(await logo(ID.custA, `${ID.fA}/logo.png`)).toMatch(/not allowed/);
    expect(await logo(ID.staffA, null)).toBeNull();
  });
  it('the logo folder in storage is writable only by the Master or White-label staff of that franchise', async () => {
    const put = (who: string, folder: string) => errorOf(db, who, `insert into storage.objects (bucket_id, name, owner) values ('franchise-logos', '${folder}/logo.png', '${who}')`);
    expect(await put(ID.staffA, ID.fA)).not.toBeNull(); // Standard
    await plan(ID.master, ID.fA, 'white_label', null);
    expect(await put(ID.staffA, ID.fA)).toBeNull();
    expect(await put(ID.staffA, ID.fB)).not.toBeNull();
    expect(await put(ID.custA, ID.fA)).not.toBeNull();
    expect(await put(ID.vendorA, ID.fA)).not.toBeNull();
    expect(await put(ID.master, ID.fB)).toBeNull();
    expect(await put(ID.staffA, 'not-a-franchise')).not.toBeNull();
    expect(await as(db, 'anon', `select name from storage.objects where bucket_id = 'franchise-logos'`)).toHaveLength(2);
  });
});
