"""Patch 255: discount price, database part. Migration 0073 is built from the real text of the three latest functions (save_vendor_shop 0005, place_order 0015, public_shop 0032) with exact, single-match replacements, so nothing is retyped by hand."""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch, ROOT
p = Patch("255_discount_price_db")
M = ROOT / "supabase/migrations"

def grab(file, start_marker):
    text = (M / file).read_text(encoding="utf-8")
    i = text.index(start_marker)
    j = text.index("end $$;", i) + len("end $$;")
    return text[i:j]

def swap(text, old, new):
    if text.count(old) != 1:
        p.abort(f"expected exactly one match for: {old[:80]!r} (found {text.count(old)})")
    return text.replace(old, new)

save = grab("0005_vendor_shop_sync.sql", "create function public.save_vendor_shop")
save = save.replace("create function public.save_vendor_shop", "create or replace function public.save_vendor_shop", 1)
save = swap(save, "  dur integer;\nbegin", "  dur integer; disc integer; disc_end date;\nbegin")
save = swap(save, "    dur := nullif(o->>'durationMinutes', '')::integer;\n", """    if coalesce(o->>'discountPriceMinor', '') <> '' and (o->>'discountPriceMinor') !~ '^[0-9]{1,9}$' then raise exception 'invalid discount price'; end if;
    disc := nullif(o->>'discountPriceMinor', '')::integer;
    if disc is not null and disc >= (o->>'priceMinor')::integer then raise exception 'the discount price must be below the normal price'; end if;
    disc_end := null;
    if coalesce(o->>'discountEndsOn', '') <> '' then
      if disc is null then raise exception 'a discount end date needs a discount price'; end if;
      if (o->>'discountEndsOn') !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' then raise exception 'invalid discount end date'; end if;
      disc_end := (o->>'discountEndsOn')::date;
    end if;
    dur := nullif(o->>'durationMinutes', '')::integer;
""")
save = swap(save, "title = btrim(o->>'title'), price_minor = (o->>'priceMinor')::integer,", "title = btrim(o->>'title'), price_minor = (o->>'priceMinor')::integer, discount_price_minor = disc, discount_ends_on = disc_end,")
save = swap(save, "insert into offers (franchise_id, vendor_id, category_id, title, price_minor, price_is_from,", "insert into offers (franchise_id, vendor_id, category_id, title, price_minor, discount_price_minor, discount_ends_on, price_is_from,")
save = swap(save, "(o->>'priceMinor')::integer,\n              coalesce((o->>'priceIsFrom')::boolean, false), dur,", "(o->>'priceMinor')::integer, disc, disc_end,\n              coalesce((o->>'priceIsFrom')::boolean, false), dur,")

place = grab("0015_shop_front_cart.sql", "create function public.place_order(")
place = place.replace("create function public.place_order(", "create or replace function public.place_order(", 1)
place = swap(place, "total := total + off.price_minor * qty;", "total := total + app.effective_price(off) * qty;")
place = swap(place, "insert into order_items (order_id, franchise_id, offer_id, title, price_minor, quantity)\n    values (new_id, v.franchise_id, off.id, off.title, off.price_minor, (item->>'quantity')::integer);",
 "insert into order_items (order_id, franchise_id, offer_id, title, price_minor, normal_price_minor, quantity)\n    values (new_id, v.franchise_id, off.id, off.title, app.effective_price(off), off.price_minor, (item->>'quantity')::integer);")

shop = grab("0032_beta_founding.sql", "create or replace function public.public_shop(p_vendor uuid)")
shop = swap(shop, "'price_minor', o.price_minor, 'section_id', o.section_id,",
 "'price_minor', o.price_minor, 'section_id', o.section_id,\n                'discount_price_minor', case when app.discount_live(o) then o.discount_price_minor end,\n                'discount_ends_on', case when app.discount_live(o) then o.discount_ends_on end,\n                'discount_percent', case when app.discount_live(o) and o.price_minor > 0 then round((o.price_minor - o.discount_price_minor) * 100.0 / o.price_minor)::integer end,")

sql = f"""-- Release 1 (Foundation): a Vendor can give an offer a Discount price, optionally until a day.
-- Orders charge the discount while it is live and keep the Normal price on each order line.
-- Names (MASTER_PLAN section 14): Normal price, Discount price, Discount ends on.

alter table offers
  add column discount_price_minor integer check (discount_price_minor is null or discount_price_minor >= 0),
  add column discount_ends_on date,
  add constraint offers_discount_below_price check (discount_price_minor is null or discount_price_minor < price_minor),
  add constraint offers_discount_end_needs_discount check (discount_ends_on is null or discount_price_minor is not null);

-- The price the Customer was charged is price_minor; the Normal price at that time is kept beside it.
alter table order_items add column normal_price_minor integer check (normal_price_minor is null or normal_price_minor >= 0);

-- A discount is live until the end of its last day, counted in the territory's time zone (franchises.timezone).
create function app.discount_live(o offers) returns boolean language sql stable security definer set search_path = public as $$
  select o.discount_price_minor is not null
     and (o.discount_ends_on is null or o.discount_ends_on >= (now() at time zone (select f.timezone from franchises f where f.id = o.franchise_id))::date)
$$;
create function app.effective_price(o offers) returns integer language sql stable security definer set search_path = public as $$
  select case when app.discount_live(o) then o.discount_price_minor else o.price_minor end
$$;
revoke all on function app.discount_live(offers) from public;
revoke all on function app.effective_price(offers) from public;
grant execute on function app.discount_live(offers) to anon, authenticated;
grant execute on function app.effective_price(offers) to anon, authenticated;

{save}

{place}

{shop}
"""
p.create("supabase/migrations/0073_discount_price.sql", sql)
p.replace_once("packages/db-tests/src/harness.ts", "  await db.exec(migration('0072_country_settings.sql'));", "  await db.exec(migration('0072_country_settings.sql'));\n  await db.exec(migration('0073_discount_price.sql'));")
p.create("packages/db-tests/src/discountPrice.test.ts", r"""import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
beforeEach(async () => { db = await makeDb(); });

const CAT = '00000000-0000-4000-8000-000000000101';
const hours = [{ weekday: 1, start: '09:00', end: '17:00' }];
const offer = (extra: Record<string, unknown> = {}) => ({ title: 'Fix tap', priceMinor: 35000, priceIsFrom: false, durationMinutes: 60, serviceLocation: 'at_customer', paymentMethods: ['cash'], active: true, ...extra });
const shop = (o: Record<string, unknown>) => ({ shopName: 'New Shop', categoryId: CAT, lat: 13.75, lng: 100.5, schedule: hours, offers: [o] });
const q = (v: unknown) => `'${JSON.stringify(v).replace(/'/g, "''")}'::jsonb`;
const save = (who: string, o: Record<string, unknown>) => as(db, who, `select public.save_vendor_shop(${q(shop(o))})`);
const today = `(now() at time zone 'Asia/Bangkok')::date`;
const one = `'[{"offer_id":"${ID.offerA}","quantity":2}]'::jsonb`;
const order = async () => {
  const [r] = await as<{ id: string }>(db, ID.custA, `select public.place_order('${ID.vendorA}', ${one}, null, 'cash') as id`);
  const o = (await db.query<{ locked_price_minor: number }>(`select locked_price_minor from orders where id = '${r!.id}'`)).rows[0]!;
  const i = (await db.query<{ price_minor: number; normal_price_minor: number }>(`select price_minor, normal_price_minor from order_items where order_id = '${r!.id}'`)).rows[0]!;
  return { total: o.locked_price_minor, line: i };
};

describe('discount price', () => {
  it('the database refuses a discount that is not below the normal price', async () => {
    expect(await errorOf(db, ID.master, `update offers set discount_price_minor = 30000 where id = '${ID.offerA}'`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `update offers set discount_price_minor = 31000 where id = '${ID.offerA}'`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `update offers set discount_ends_on = '2030-01-01' where id = '${ID.offerA}'`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `update offers set discount_price_minor = 20000 where id = '${ID.offerA}'`)).toBeNull();
  });
  it('a Vendor saves a discount with an end day; bad pairs are refused with a clear message', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.save_vendor_shop(${q(shop(offer({ discountPriceMinor: 35000 })))})`)).toContain('below the normal price');
    expect(await errorOf(db, ID.vendorA, `select public.save_vendor_shop(${q(shop(offer({ discountPriceMinor: 'abc' })))})`)).toContain('invalid discount price');
    expect(await errorOf(db, ID.vendorA, `select public.save_vendor_shop(${q(shop(offer({ discountEndsOn: '2030-01-01' })))})`)).toContain('needs a discount price');
    expect(await errorOf(db, ID.vendorA, `select public.save_vendor_shop(${q(shop(offer({ discountPriceMinor: 20000, discountEndsOn: '1 Jan' })))})`)).toContain('invalid discount end date');
    await save(ID.vendorA, offer({ discountPriceMinor: 20000, discountEndsOn: '2030-01-01' }));
    const row = (await db.query<{ discount_price_minor: number; discount_ends_on: string }>(`select discount_price_minor, to_char(discount_ends_on, 'YYYY-MM-DD') as discount_ends_on from offers where vendor_id = '${ID.vendorA}' and active`)).rows[0]!;
    expect(row).toEqual({ discount_price_minor: 20000, discount_ends_on: '2030-01-01' });
    await save(ID.vendorA, offer());
    const gone = (await db.query<{ discount_price_minor: number | null }>(`select discount_price_minor from offers where vendor_id = '${ID.vendorA}' and active`)).rows[0]!;
    expect(gone.discount_price_minor).toBeNull();
  });
  it('an order charges the discount and keeps the normal price on its line', async () => {
    expect(await order()).toEqual({ total: 60000, line: { price_minor: 30000, normal_price_minor: 30000 } });
    await su(`update offers set discount_price_minor = 20000 where id = '${ID.offerA}'`);
    expect(await order()).toEqual({ total: 40000, line: { price_minor: 20000, normal_price_minor: 30000 } });
  });
  it('a discount lasts through its last day in the territory time zone, then the normal price returns', async () => {
    await su(`update offers set discount_price_minor = 20000, discount_ends_on = ${today} where id = '${ID.offerA}'`);
    expect((await order()).total).toBe(40000);
    await su(`update offers set discount_ends_on = ${today} - 1 where id = '${ID.offerA}'`);
    expect((await order()).total).toBe(60000);
  });
  it('the shop page shows the normal price, the live discount and the percent saved', async () => {
    const offers = async () => (await as<{ r: { offers: { price_minor: number; discount_price_minor: number | null; discount_percent: number | null; discount_ends_on: string | null }[] } }>(db, 'anon', `select public.public_shop('${ID.vendorA}') as r`))[0]!.r.offers;
    await su(`update offers set discount_price_minor = 20000, discount_ends_on = ${today} + 3 where id = '${ID.offerA}'`);
    const live = (await offers()).find((o) => o.price_minor === 30000)!;
    expect(live).toMatchObject({ price_minor: 30000, discount_price_minor: 20000, discount_percent: 33 });
    expect(live.discount_ends_on).not.toBeNull();
    await su(`update offers set discount_ends_on = ${today} - 1 where id = '${ID.offerA}'`);
    expect((await offers()).find((o) => o.price_minor === 30000)).toMatchObject({ discount_price_minor: null, discount_percent: null, discount_ends_on: null });
  });
});
""")
p.apply()
