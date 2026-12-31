"""Patch 331, found in the Simulator: (1) offers, Service badges and Sponsored follow the Country a visitor picked (migration 0118); (2) the picture of an
offer card comes from the offer's own service; (3) the tabs are drawn again when the Country's colours change; (4) one shop with damaged opening hours no
longer replaces the whole live list with the built-in sample shops. Plan: Country button, Country banner, Offer cards, Service badge (Names table)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch('331_visitor_country_offers')
p.create('supabase/migrations/0118_visitor_offers.sql', '''-- A visitor's offers follow the Country they picked (Country button, 0117). Before, a visitor always got the first Country's Offer cards, Service badges,
-- Offer tags and Sponsored vendors. A signed-in person cannot use this to look into another Country (app.person_country ignores the value for them).
-- Offer cards also say which service the offer belongs to, for the picture of an offer without a photo.
drop function public.offer_cards(double precision, double precision, integer);
create function public.offer_cards(p_lat double precision default null, p_lng double precision default null, p_limit integer default null, p_country uuid default null) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare c countries; cap integer;
begin
  select * into c from countries where id = app.person_country(p_country);
  if c.id is null or not c.offer_cards_enabled then return '[]'::jsonb; end if;
  cap := least(coalesce(p_limit, c.offer_cards_limit), c.offer_cards_limit);
  return coalesce((select jsonb_agg(to_jsonb(r) order by r.distance_m nulls last, r.discount_percent desc, r.offer_id) from (
    select * from (
      select d.offer_id, d.vendor_id, d.category_id, d.shop_name, d.title, d.price_minor, d.discount_price_minor, d.discount_ends_on, d.photo_path, d.discount_percent,
             (select f.currency from offers f where f.id = d.offer_id) as currency,
             case when p_lat is null or p_lng is null or d.lat is null or d.lng is null then null
                  else round((2 * 6371000 * asin(sqrt(least(1, power(sin(radians(d.lat - p_lat) / 2), 2) + cos(radians(p_lat)) * cos(radians(d.lat)) * power(sin(radians(d.lng - p_lng) / 2), 2)))))::numeric) end as distance_m
      from app.live_discounts d where d.country_id = c.id) q
    order by q.distance_m nulls last, q.discount_percent desc, q.offer_id limit cap) r), '[]'::jsonb);
end $$;

drop function public.category_offer_percents();
create function public.category_offer_percents(p_country uuid default null) returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('category_id', x.category_id, 'percent', x.p) order by x.category_id), '[]'::jsonb)
  from (select d.category_id, max(d.discount_percent) as p from app.live_discounts d
        where d.country_id = app.person_country(p_country) and d.category_id is not null group by d.category_id) x
$$;

drop function public.vendor_offer_percents();
create function public.vendor_offer_percents(p_country uuid default null) returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('vendor_id', x.vendor_id, 'percent', x.p) order by x.vendor_id), '[]'::jsonb)
  from (select d.vendor_id, max(d.discount_percent) as p from app.live_discounts d
        where d.country_id = app.person_country(p_country) group by d.vendor_id) x
$$;

drop function public.search_ranks();
create function public.search_ranks(p_country uuid default null) returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', sc.vendor_id, 'score', sc.score, 'pinned', (p.vendor_id is not null or fp.vendor_id is not null), 'top_rated', t.vendor_id is not null,
    'sponsored', sp.vendor_id is not null, 'distance_points', (select distance_points_per_km from ranking_settings))), '[]'::jsonb)
  from app.vendor_scores() sc left join vendor_pins p on p.vendor_id = sc.vendor_id left join app.top_rated_ids() t on t.vendor_id = sc.vendor_id
  left join franchise_pins fp on fp.vendor_id = sc.vendor_id and fp.franchise_id = app.my_franchise()
  left join sponsored_vendors sp on sp.vendor_id = sc.vendor_id and sp.starts_at <= now() and (sp.ends_at is null or sp.ends_at > now())
    and (sp.country_id is null or sp.country_id = app.person_country(p_country))
$$;

revoke all on function public.offer_cards(double precision, double precision, integer, uuid), public.category_offer_percents(uuid), public.vendor_offer_percents(uuid), public.search_ranks(uuid) from public;
grant execute on function public.offer_cards(double precision, double precision, integer, uuid), public.category_offer_percents(uuid), public.vendor_offer_percents(uuid), public.search_ranks(uuid) to anon, authenticated;
''')
h = 'packages/db-tests/src/harness.ts'
p.replace_once(h, "  await db.exec(migration('0117_pick_country.sql'));\n", "  await db.exec(migration('0117_pick_country.sql'));\n  await db.exec(migration('0118_visitor_offers.sql'));\n")
p.replace_once('packages/db-tests/src/pickCountry.test.ts', "  it('an open order must be finished first;", """  it('offers, Service badges and Offer tags follow the Country a visitor picked, and never another one for a signed-in person', async () => {
    await su(`update offers set discount_price_minor = 20000 where id = '${ID.offerA}'`);
    const read = async (who: string, sent: string) => (await as<{ c: { offer_id: string; category_id: string }[]; s: unknown[]; v: unknown[] }>(db, who,
      `select public.offer_cards(p_country => '${sent}') as c, public.category_offer_percents('${sent}') as s, public.vendor_offer_percents('${sent}') as v`))[0]!;
    const visitor = await read('anon', th);
    expect(visitor.c.map((x) => x.offer_id)).toEqual([ID.offerA]);
    expect(visitor.c[0]!.category_id).toBeTruthy();
    expect([visitor.s.length, visitor.v.length]).toEqual([1, 1]);
    expect(await read('anon', jp)).toEqual({ c: [], s: [], v: [] });
    expect((await read(ID.custA, jp)).c).toHaveLength(1); // still Thailand: the server knows where this person is
  });
  it('an open order must be finished first;""")
s = 'packages/supabase/src/shopfront.ts'
p.replace_once(s, "async offerCards(center: { lat: number; lng: number } | null, limit?: number)", "async offerCards(center: { lat: number; lng: number } | null, visitorCountry: string | null = null, limit?: number)")
p.replace_once(s, "p_limit: limit ?? null });", "p_limit: limit ?? null, p_country: visitorCountry });")
p.replace_once(s, "async offerPercents(): Promise<ApiResult<Record<string, number>>> {\n      const { data, error } = await client.rpc('vendor_offer_percents');", "async offerPercents(visitorCountry: string | null = null): Promise<ApiResult<Record<string, number>>> {\n      const { data, error } = await client.rpc('vendor_offer_percents', { p_country: visitorCountry });")
p.replace_once(s, "async categoryPercents(): Promise<ApiResult<Record<string, number>>> {\n      const { data, error } = await client.rpc('category_offer_percents');", "async categoryPercents(visitorCountry: string | null = null): Promise<ApiResult<Record<string, number>>> {\n      const { data, error } = await client.rpc('category_offer_percents', { p_country: visitorCountry });")
t = 'packages/types/src/shopfront.ts'
p.replace_once(t, "vendor_id: z.string().uuid(), shop_name: z.string().nullable().optional(), title: z.string(),", "vendor_id: z.string().uuid(), category_id: z.string().uuid().nullable().optional(), shop_name: z.string().nullable().optional(), title: z.string(),")
p.replace_once(t, "export type OfferCard = { offerId: string; vendorId: string; shopName", "export type OfferCard = { offerId: string; vendorId: string; categoryId: string | null; shopName")
p.replace_once(t, "  offerId: r.offer_id, vendorId: r.vendor_id, shopName: r.shop_name ?? '', title: r.title, priceMinor", "  offerId: r.offer_id, vendorId: r.vendor_id, categoryId: r.category_id ?? null, shopName: r.shop_name ?? '', title: r.title, priceMinor")
p.replace_once('packages/types/src/shopfront.test.ts', "toEqual({ offerId: ID, vendorId: ID2, shopName: 'Shop', title: 'Fix tap'", "toEqual({ offerId: ID, vendorId: ID2, categoryId: null, shopName: 'Shop', title: 'Fix tap'")
w = 'apps/customer/src/home/CustomerWidgets.tsx'
p.replace_once(w, "  const [cards, setCards] = useState<OfferCard[]>([]);\n", "  const { visitorCountry } = useCountry();\n  const [cards, setCards] = useState<OfferCard[]>([]);\n")
p.replace_once(w, "offerCards({ lat, lng }).then", "offerCards({ lat, lng }, visitorCountry).then")
p.replace_once(w, "  }, [apis, lat, lng]));", "  }, [apis, lat, lng, visitorCountry]));")
p.replace_once(w, "pictureWithout(data, data.catalog.vendors.find((v) => v.id === c.vendorId)?.categoryId ?? null)", "pictureWithout(data, c.categoryId)")
p.replace_once(w, "  const [percents, setPercents] = useState<Record<string, number>>({});\n", "  const { visitorCountry } = useCountry();\n  const [percents, setPercents] = useState<Record<string, number>>({});\n")
p.replace_once(w, "categoryPercents().then((r) => { if (alive && r.ok) setPercents(r.data); });\n    return () => { alive = false; };\n  }, [apis]));", "categoryPercents(visitorCountry).then((r) => { if (alive && r.ok) setPercents(r.data); });\n    return () => { alive = false; };\n  }, [apis, visitorCountry]));")
o = 'apps/customer/src/state/useShopsWithOffers.ts'
p.replace_once(o, "import { useApis } from './session';\n", "import { useCountry } from './country';\nimport { useApis } from './session';\n")
p.replace_once(o, "  const apis = useApis();\n", "  const apis = useApis();\n  const { visitorCountry } = useCountry();\n")
p.replace_once(o, "offerPercents()", "offerPercents(visitorCountry)")
p.replace_once(o, "  }, [apis]);", "  }, [apis, visitorCountry]);")
c = 'apps/customer/src/data/useCatalog.ts'
p.replace_once(c, "import { useAuth } from '../state/session';\n", "import { useCountry } from '../state/country';\nimport { useAuth } from '../state/session';\n")
p.replace_once(c, "  const { client } = useAuth();\n", "  const { client } = useAuth();\n  const { visitorCountry } = useCountry();\n")
p.replace_once(c, "client.rpc('search_ranks'),", "client.rpc('search_ranks', { p_country: visitorCountry }),")
p.replace_once(c, "    return () => { alive = false; };\n  }, [client]);", "    return () => { alive = false; };\n  }, [client, visitorCountry]);")
l = 'apps/customer/app/(tabs)/_layout.tsx'
p.replace_once(l, "import { useAuth, useInbox } from '../../src/state/session';\n", "import { useCountry } from '../../src/state/country';\nimport { useAuth, useInbox } from '../../src/state/session';\n")
p.replace_once(l, "  const { status } = useAuth();\n", "  const { status } = useAuth();\n  const { version } = useCountry(); // another Country can have other colours: the tabs and their screens are drawn again\n")
p.replace_once(l, "    <Tabs\n", "    <Tabs\n      key={version}\n")
r = 'packages/discovery/src/rows.ts'
p.replace_once(r, "  schedule: z.array(ScheduleSlotSchema),\n", "  /** Hours that cannot be read count as no hours: only that shop is affected, never the whole list. */\n  schedule: z.array(ScheduleSlotSchema).catch([]),\n")
rt = 'packages/discovery/src/rows.test.ts'
p.replace_once(rt, "import { listingsFromRows } from './rows';", "import { listingsFromRows, VendorRowSchema } from './rows';")
p.replace_once(rt, "  it('has no price when", """  it('a shop with damaged opening hours has no hours, and the other shops still load', () => {
    const good = [{ weekday: 1, start: '09:00', end: '18:00' }];
    const rows = VendorRowSchema.array().parse([row(1, { schedule: [{ day: 1, open: '09:00', close: '18:00' }] }), row(2, { schedule: good })]);
    expect(rows.map((r) => r.schedule)).toEqual([[], good]);
  });
  it('has no price when""")
x = 'readme.txt'
p.replace_once(x, "SQL migrations, 0001 to 0117.", "SQL migrations, 0001 to 0118.")
p.replace_once(x, "in number order, 0001 to 0117 (", "in number order, 0001 to 0118 (")
p.replace_once(x, "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-31  Customer app, found in the Simulator (patch 331, migration 0118, applied to TEST): a visitor's offers, Service badges and Sponsored vendors follow the country on the Country button; an offer without a photo shows its service's picture; the tabs change colour with the country; one shop with damaged opening hours no longer makes the app show the built-in sample shops.\n", done_if='(patch 331,')
p.replace_once('docs/STATUS.md', "- Next for the look: the Simulator check, then Activity,", "- Simulator check of Home (2026-12-31, patch 331, migration 0118 applied to TEST): Home matches the design on an iPhone 17. Fixed there: visitor offers follow the picked Country, offer pictures, tab colours, and one shop with damaged opening hours made the whole app fall back to sample shops (all dummy shops on TEST had that; their hours were corrected). Patch 330: the build scripts run pod install, so a build works after npm install moved a package.\n- Next for the look: Activity,", done_if='(2026-12-31, patch 331,')
p.apply()
