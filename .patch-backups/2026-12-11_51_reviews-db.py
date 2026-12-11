"""Phase 8b: reviews and ratings in the database (migration 0012) plus its tests.
Adds: review_tag_codes, reviews, vendor_rating_stats, review_votes, review_reports, customer_ratings, the checked write functions,
the public vendor_reviews list, and a public photo bucket. The test harness now loads 0012.
Follows docs/MASTER_PLAN.md "Reviews" and "Review profile", the function pattern of 0008_push_tokens.sql, the photo-path rule of
set_vendor_photo (0005) and the reward hook app.award (0007).
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_51_reviews-db.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

SQL = r'''-- 0012: reviews and ratings (Phase 8). Follows docs/MASTER_PLAN.md "Reviews" and "Review profile".
-- A review exists only for a finished order, and apps change reviews only through the functions below (no direct table writes).
-- Not here yet: photo screening (needs the paid image service) and push messages about new reviews.

-- ===== Tags: admin can add or switch off; the apps show a translated label for each code =====
create table review_tag_codes (
  code text primary key check (code ~ '^[a-z][a-z0-9_]{1,30}$'),
  active boolean not null default true
);
insert into review_tag_codes (code) values ('on_time'), ('polite'), ('clean_work'), ('fair_price'), ('good_communication'), ('went_above');

-- ===== Reviews =====
create table reviews (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  order_id uuid not null unique references orders(id) on delete cascade,
  vendor_id uuid not null references vendors(id) on delete cascade,
  customer_id uuid not null references profiles(id) on delete cascade,
  rating smallint not null check (rating between 1 and 5),
  body text check (body is null or char_length(body) <= 2000),
  tags text[] not null default '{}' check (cardinality(tags) <= 5),
  photo_paths text[] not null default '{}' check (cardinality(photo_paths) <= 4),
  status text not null default 'published' check (status in ('published', 'hidden')),
  vendor_reply text check (vendor_reply is null or char_length(vendor_reply) between 1 and 1000),
  vendor_replied_at timestamptz,
  helpful_count integer not null default 0 check (helpful_count >= 0),
  created_at timestamptz not null default now()
);
create index reviews_vendor_idx on reviews (vendor_id, status, created_at desc);
create index reviews_customer_idx on reviews (customer_id);

-- Numbers shown on the review profile. Kept by a trigger from the published reviews; nobody writes this table.
create table vendor_rating_stats (
  vendor_id uuid primary key references vendors(id) on delete cascade,
  review_count integer not null default 0,
  rating_sum integer not null default 0,
  star_counts integer[] not null default '{0,0,0,0,0}',   -- reviews with 1, 2, 3, 4, 5 stars
  tag_counts jsonb not null default '{}'::jsonb,           -- {"on_time": 42, ...}
  rating_average numeric(3, 2) generated always as (case when review_count = 0 then null else round(rating_sum::numeric / review_count, 2) end) stored
);

create function app.refresh_vendor_rating(p_vendor uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  if not exists (select 1 from vendors where id = p_vendor) then return; end if;
  insert into vendor_rating_stats (vendor_id, review_count, rating_sum, star_counts, tag_counts)
  select p_vendor, count(*)::integer, coalesce(sum(r.rating), 0)::integer,
         array[count(*) filter (where r.rating = 1), count(*) filter (where r.rating = 2), count(*) filter (where r.rating = 3),
               count(*) filter (where r.rating = 4), count(*) filter (where r.rating = 5)]::integer[],
         coalesce((select jsonb_object_agg(t.tag, t.n) from (select u.tag, count(*) as n from reviews x, unnest(x.tags) as u(tag)
                   where x.vendor_id = p_vendor and x.status = 'published' group by u.tag) t), '{}'::jsonb)
  from reviews r where r.vendor_id = p_vendor and r.status = 'published'
  on conflict (vendor_id) do update set review_count = excluded.review_count, rating_sum = excluded.rating_sum,
    star_counts = excluded.star_counts, tag_counts = excluded.tag_counts;
end $$;
revoke all on function app.refresh_vendor_rating(uuid) from public, anon, authenticated;

create function app.on_review_change() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if tg_op = 'DELETE' then perform app.refresh_vendor_rating(old.vendor_id); return old; end if;
  perform app.refresh_vendor_rating(new.vendor_id);
  return new;
end $$;
revoke all on function app.on_review_change() from public, anon, authenticated;
create trigger reviews_stats after insert or update of status, rating or delete on reviews for each row execute function app.on_review_change();

-- ===== Helpful votes, reports, private customer ratings =====
create table review_votes (
  review_id uuid not null references reviews(id) on delete cascade,
  user_id uuid not null references profiles(id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (review_id, user_id)
);

create table review_reports (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  review_id uuid not null references reviews(id) on delete cascade,
  reporter_id uuid not null references profiles(id) on delete cascade,
  reason text not null check (reason in ('spam', 'offensive', 'fake', 'personal_info', 'other')),
  note text check (note is null or char_length(note) <= 500),
  status text not null default 'open' check (status in ('open', 'hidden', 'dismissed')),
  created_at timestamptz not null default now(),
  resolved_by uuid references profiles(id),
  resolved_at timestamptz,
  unique (review_id, reporter_id)
);
create index review_reports_open_idx on review_reports (franchise_id, status, created_at);

-- Vendors rate customers privately. Only that vendor and the admins can read it.
create table customer_ratings (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  order_id uuid not null unique references orders(id) on delete cascade,
  vendor_id uuid not null references vendors(id) on delete cascade,
  customer_id uuid not null references profiles(id) on delete cascade,
  rating smallint not null check (rating between 1 and 5),
  note text check (note is null or char_length(note) <= 500),
  created_at timestamptz not null default now()
);

-- ===== Who can read what =====
alter table review_tag_codes enable row level security;
alter table reviews enable row level security;
alter table vendor_rating_stats enable row level security;
alter table review_votes enable row level security;
alter table review_reports enable row level security;
alter table customer_ratings enable row level security;

create policy review_tag_codes_read on review_tag_codes for select to anon, authenticated using (active or app.is_master());
create policy review_tag_codes_master on review_tag_codes for all to authenticated using (app.is_master()) with check (app.is_master());
-- The public list of reviews goes through vendor_reviews() below. The table itself is for the author, the shop and the admins.
create policy reviews_read on reviews for select to authenticated
  using (customer_id = auth.uid() or (vendor_id = auth.uid() and status = 'published') or app.is_master() or app.is_staff_of(franchise_id));
-- Same visibility as the shop row: whoever can see the vendor can see its numbers.
create policy rating_stats_read on vendor_rating_stats for select to anon, authenticated
  using (exists (select 1 from vendors v where v.id = vendor_id));
create policy review_votes_own on review_votes for select to authenticated using (user_id = auth.uid());
create policy review_reports_read on review_reports for select to authenticated
  using (reporter_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy customer_ratings_read on customer_ratings for select to authenticated
  using (vendor_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));

grant select on review_tag_codes, vendor_rating_stats to anon;
grant select, insert, update, delete on review_tag_codes to authenticated;
grant select on reviews, vendor_rating_stats, review_votes, review_reports, customer_ratings to authenticated;

-- ===== Writing a review =====
create function public.submit_review(p_order uuid, p_rating integer, p_body text, p_tags text[], p_photo_paths text[]) returns uuid
language plpgsql security definer set search_path = public as $$
declare
  o orders%rowtype;
  v_body text := nullif(btrim(coalesce(p_body, '')), '');
  v_tags text[] := coalesce(p_tags, '{}');
  v_photos text[] := coalesce(p_photo_paths, '{}');
  rid uuid;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null or o.customer_id <> auth.uid() then raise exception 'order not found'; end if;
  if o.status <> 'done' then raise exception 'you can review an order after it is done'; end if;
  if exists (select 1 from reviews where order_id = p_order) then raise exception 'this order already has a review'; end if;
  if p_rating is null or p_rating not between 1 and 5 then raise exception 'rating must be 1 to 5'; end if;
  if v_body is not null and char_length(v_body) > 2000 then raise exception 'the review is too long'; end if;
  if cardinality(v_tags) > 5 then raise exception 'use at most 5 tags'; end if;
  if exists (select 1 from unnest(v_tags) as t(tag) group by tag having count(*) > 1) then raise exception 'tags must not repeat'; end if;
  if exists (select 1 from unnest(v_tags) as t(tag) where not exists (select 1 from review_tag_codes c where c.code = t.tag and c.active)) then
    raise exception 'unknown tag';
  end if;
  if cardinality(v_photos) > 4 then raise exception 'at most 4 photos'; end if;
  if exists (select 1 from unnest(v_photos) as t(path) where t.path !~ ('^' || auth.uid()::text || '/[A-Za-z0-9._-]{1,100}$')) then
    raise exception 'photos must be in your own folder';
  end if;
  insert into reviews (franchise_id, order_id, vendor_id, customer_id, rating, body, tags, photo_paths)
  values (o.franchise_id, o.id, o.vendor_id, o.customer_id, p_rating, v_body, v_tags, v_photos)
  returning id into rid;
  -- Coins follow the rules the Master set (no rule means no coins).
  perform app.award(o.customer_id, 'review_written', 'customer');
  if cardinality(v_photos) > 0 then perform app.award(o.customer_id, 'review_with_photo', 'customer'); end if;
  if p_rating = 5 then perform app.award(o.vendor_id, 'review_5_star', 'vendor'); end if;
  return rid;
end $$;

create function public.reply_to_review(p_review uuid, p_text text) returns void
language plpgsql security definer set search_path = public as $$
declare v_text text := btrim(coalesce(p_text, ''));
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if v_text = '' then raise exception 'the reply is empty'; end if;
  if char_length(v_text) > 1000 then raise exception 'the reply is too long'; end if;
  update reviews set vendor_reply = v_text, vendor_replied_at = now() where id = p_review and vendor_id = auth.uid() and status = 'published';
  if not found then raise exception 'review not found'; end if;
end $$;

create function public.set_review_helpful(p_review uuid, p_on boolean) returns integer
language plpgsql security definer set search_path = public as $$
declare r reviews%rowtype; n integer;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into r from reviews where id = p_review and status = 'published';
  if r.id is null or not exists (select 1 from vendors v where v.id = r.vendor_id and v.approved and v.published) then raise exception 'review not found'; end if;
  if auth.uid() in (r.customer_id, r.vendor_id) then raise exception 'you cannot vote on your own review'; end if;
  if p_on then
    insert into review_votes (review_id, user_id) values (p_review, auth.uid()) on conflict do nothing;
  else
    delete from review_votes where review_id = p_review and user_id = auth.uid();
  end if;
  update reviews set helpful_count = (select count(*) from review_votes where review_id = p_review) where id = p_review returning helpful_count into n;
  return n;
end $$;

create function public.report_review(p_review uuid, p_reason text, p_note text) returns void
language plpgsql security definer set search_path = public as $$
declare r reviews%rowtype; v_note text := nullif(btrim(coalesce(p_note, '')), '');
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_reason is null or p_reason not in ('spam', 'offensive', 'fake', 'personal_info', 'other') then raise exception 'unknown reason'; end if;
  if v_note is not null and char_length(v_note) > 500 then raise exception 'the note is too long'; end if;
  select * into r from reviews where id = p_review and status = 'published';
  if r.id is null then raise exception 'review not found'; end if;
  if auth.uid() = r.customer_id then raise exception 'you cannot report your own review'; end if;
  insert into review_reports (franchise_id, review_id, reporter_id, reason, note) values (r.franchise_id, r.id, auth.uid(), p_reason, v_note)
  on conflict (review_id, reporter_id) do nothing;
end $$;

-- ===== Moderation (the Master, or staff of the review's franchise) =====
create function public.resolve_review_report(p_report uuid, p_action text) returns void
language plpgsql security definer set search_path = public as $$
declare rep review_reports%rowtype;
begin
  select * into rep from review_reports where id = p_report;
  if rep.id is null or not (app.is_master() or app.is_staff_of(rep.franchise_id)) then raise exception 'not allowed'; end if;
  if p_action = 'hide' then
    update reviews set status = 'hidden' where id = rep.review_id;
    update review_reports set status = 'hidden', resolved_by = auth.uid(), resolved_at = now() where review_id = rep.review_id and status = 'open';
  elsif p_action = 'dismiss' then
    update review_reports set status = 'dismissed', resolved_by = auth.uid(), resolved_at = now() where id = p_report and status = 'open';
  else
    raise exception 'unknown action';
  end if;
end $$;

create function public.set_review_status(p_review uuid, p_status text) returns void
language plpgsql security definer set search_path = public as $$
declare r reviews%rowtype;
begin
  select * into r from reviews where id = p_review;
  if r.id is null or not (app.is_master() or app.is_staff_of(r.franchise_id)) then raise exception 'not allowed'; end if;
  if p_status not in ('published', 'hidden') then raise exception 'unknown status'; end if;
  update reviews set status = p_status where id = p_review;
  if p_status = 'hidden' then
    update review_reports set status = 'hidden', resolved_by = auth.uid(), resolved_at = now() where review_id = p_review and status = 'open';
  end if;
end $$;

-- ===== A vendor rates a customer, privately =====
create function public.rate_customer(p_order uuid, p_rating integer, p_note text) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; v_note text := nullif(btrim(coalesce(p_note, '')), '');
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null or o.vendor_id <> auth.uid() then raise exception 'order not found'; end if;
  if o.status <> 'done' then raise exception 'you can rate a customer after the order is done'; end if;
  if p_rating is null or p_rating not between 1 and 5 then raise exception 'rating must be 1 to 5'; end if;
  if v_note is not null and char_length(v_note) > 500 then raise exception 'the note is too long'; end if;
  if exists (select 1 from customer_ratings where order_id = p_order) then raise exception 'you already rated this customer'; end if;
  insert into customer_ratings (franchise_id, order_id, vendor_id, customer_id, rating, note) values (o.franchise_id, o.id, o.vendor_id, o.customer_id, p_rating, v_note);
end $$;

-- ===== The public review list (anyone, signed in or not) =====
-- Shows published reviews of an approved, published shop. Reviewers appear by first name only.
create function public.vendor_reviews(p_vendor uuid, p_sort text default 'relevant', p_stars integer default null,
                                      p_with_photos boolean default false, p_tag text default null, p_limit integer default 20, p_offset integer default 0)
returns table (id uuid, rating smallint, body text, tags text[], photo_paths text[], helpful_count integer, vendor_reply text,
               vendor_replied_at timestamptz, created_at timestamptz, reviewer_name text, reviewer_review_count integer, voted_by_me boolean)
language plpgsql stable security definer set search_path = public as $$
begin
  if p_sort not in ('relevant', 'newest', 'highest', 'lowest') then raise exception 'unknown sort'; end if;
  if not exists (select 1 from vendors v where v.id = p_vendor and v.approved and v.published) then return; end if;
  return query
  select r.id, r.rating, r.body, r.tags, r.photo_paths, r.helpful_count, r.vendor_reply, r.vendor_replied_at, r.created_at,
         nullif(split_part(btrim(coalesce(p.display_name, '')), ' ', 1), ''),
         (select count(*)::integer from reviews x where x.customer_id = r.customer_id and x.status = 'published'),
         exists (select 1 from review_votes rv where rv.review_id = r.id and rv.user_id = auth.uid())
  from reviews r join profiles p on p.id = r.customer_id
  where r.vendor_id = p_vendor and r.status = 'published'
    and (p_stars is null or r.rating = p_stars)
    and (not p_with_photos or cardinality(r.photo_paths) > 0)
    and (p_tag is null or p_tag = any (r.tags))
  order by
    case when p_sort = 'highest' then r.rating end desc nulls last,
    case when p_sort = 'lowest' then r.rating end asc nulls last,
    case when p_sort = 'relevant' then r.helpful_count end desc nulls last,
    case when p_sort = 'relevant' then (r.body is not null) end desc nulls last,
    r.created_at desc
  limit least(greatest(p_limit, 1), 50) offset greatest(p_offset, 0);
end $$;

revoke all on function public.submit_review(uuid, integer, text, text[], text[]) from public, anon;
revoke all on function public.reply_to_review(uuid, text) from public, anon;
revoke all on function public.set_review_helpful(uuid, boolean) from public, anon;
revoke all on function public.report_review(uuid, text, text) from public, anon;
revoke all on function public.resolve_review_report(uuid, text) from public, anon;
revoke all on function public.set_review_status(uuid, text) from public, anon;
revoke all on function public.rate_customer(uuid, integer, text) from public, anon;
revoke all on function public.vendor_reviews(uuid, text, integer, boolean, text, integer, integer) from public;
grant execute on function public.submit_review(uuid, integer, text, text[], text[]) to authenticated;
grant execute on function public.reply_to_review(uuid, text) to authenticated;
grant execute on function public.set_review_helpful(uuid, boolean) to authenticated;
grant execute on function public.report_review(uuid, text, text) to authenticated;
grant execute on function public.resolve_review_report(uuid, text) to authenticated;
grant execute on function public.set_review_status(uuid, text) to authenticated;
grant execute on function public.rate_customer(uuid, integer, text) to authenticated;
grant execute on function public.vendor_reviews(uuid, text, integer, boolean, text, integer, integer) to anon, authenticated;

-- ===== Storage: public review photos, each customer writes only inside their own folder =====
do $$
begin
  if exists (select 1 from information_schema.schemata where schema_name = 'storage') then
    insert into storage.buckets (id, name, public) values ('review-photos', 'review-photos', true) on conflict (id) do nothing;
    execute $p$create policy review_photos_read on storage.objects for select to anon, authenticated using (bucket_id = 'review-photos')$p$;
    execute $p$create policy review_photos_insert on storage.objects for insert to authenticated
      with check (bucket_id = 'review-photos' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
  end if;
end $$;
'''

TS = r'''import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

const STAFF_B = '00000000-0000-0000-0000-0000000000b2';
let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const finish = async (id: string) => {
  await su(`update orders set status = 'accepted' where id = '${id}'`);
  await su(`update orders set status = 'started' where id = '${id}'`);
  await su(`alter table orders disable trigger orders_proof_guard`);
  await su(`update orders set proof_photo_count = 1 where id = '${id}'`);
  await su(`alter table orders enable trigger orders_proof_guard`);
  await su(`update orders set status = 'done' where id = '${id}'`);
};
/** A finished order between a customer and vendor A. */
const doneOrder = async (customer: string): Promise<string> => {
  const row = (await db.query<{ id: string }>(`insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor) values ('${ID.fA}','${customer}','${ID.vendorA}',10000) returning id`)).rows[0];
  await finish(row.id);
  return row.id;
};
const arr = (xs: string[]) => `array[${xs.map((x) => `'${x}'`).join(',')}]::text[]`;
const submitSql = (order: string, rating: number, body: string | null = 'Good job', tags: string[] = [], photos: string[] = []) =>
  `select public.submit_review('${order}', ${rating}, ${body === null ? 'null' : `'${body}'`}, ${arr(tags)}, ${arr(photos)}) as id`;
const submit = async (who: string, order: string, rating: number, body: string | null = 'Good job', tags: string[] = [], photos: string[] = []): Promise<string> =>
  (await as<{ id: string }>(db, who, submitSql(order, rating, body, tags, photos)))[0]!.id;
const listSql = (args = '') => `select rating, reviewer_name, helpful_count, voted_by_me, vendor_reply from public.vendor_reviews('${ID.vendorA}'${args})`;

beforeEach(async () => { db = await makeDb(); });

describe('submitting a review', () => {
  it('only the customer of a finished order can review it, once', async () => {
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5))).toMatch(/after it is done/);
    await finish(ID.orderA);
    expect(await errorOf(db, ID.custA2, submitSql(ID.orderA, 5))).toMatch(/order not found/);
    expect(await errorOf(db, ID.vendorA, submitSql(ID.orderA, 5))).toMatch(/order not found/);
    expect(await errorOf(db, 'anon', submitSql(ID.orderA, 5))).not.toBeNull();
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5))).toBeNull();
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 4))).toMatch(/already has a review/);
    expect(await as(db, ID.custA, 'select rating from reviews')).toEqual([{ rating: 5 }]);
  });
  it('checks the rating, text, tags and photos', async () => {
    await finish(ID.orderA);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 0))).toMatch(/rating must be 1 to 5/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 6))).toMatch(/rating must be 1 to 5/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, 'x'.repeat(2001)))).toMatch(/too long/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, 'ok', ['nonsense']))).toMatch(/unknown tag/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, 'ok', ['on_time', 'on_time']))).toMatch(/must not repeat/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, 'ok', ['on_time', 'polite', 'clean_work', 'fair_price', 'good_communication', 'went_above']))).toMatch(/at most 5 tags/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, 'ok', [], ['someone-else/p.jpg']))).toMatch(/own folder/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, 'ok', [], [1, 2, 3, 4, 5].map((n) => `${ID.custA}/p${n}.jpg`)))).toMatch(/at most 4 photos/);
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, null, ['on_time'], [`${ID.custA}/p1.jpg`]))).toBeNull(); // stars alone, text is optional
  });
  it('the Master can add a tag and then customers can use it; a vendor cannot', async () => {
    await finish(ID.orderA);
    expect(await errorOf(db, ID.vendorA, `insert into review_tag_codes (code) values ('friendly')`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `insert into review_tag_codes (code) values ('friendly')`)).toBeNull();
    expect(await errorOf(db, ID.custA, submitSql(ID.orderA, 5, 'ok', ['friendly']))).toBeNull();
  });
});

describe('rating numbers on the review profile', () => {
  it('count stars and tags, and drop a hidden review', async () => {
    await finish(ID.orderA);
    const o2 = await doneOrder(ID.custA2);
    const o3 = await doneOrder(ID.custA);
    const first = await submit(ID.custA, ID.orderA, 5, 'Great', ['on_time', 'polite']);
    await submit(ID.custA2, o2, 3, 'Fine', ['on_time']);
    await submit(ID.custA, o3, 1, null);
    const stats = `select review_count, rating_average::float8 as avg, star_counts, tag_counts from vendor_rating_stats where vendor_id = '${ID.vendorA}'`;
    expect(await as(db, 'anon', stats)).toEqual([{ review_count: 3, avg: 3, star_counts: [1, 0, 1, 0, 1], tag_counts: { on_time: 2, polite: 1 } }]);
    await as(db, ID.master, `select public.set_review_status('${first}', 'hidden')`);
    expect(await as(db, 'anon', stats)).toEqual([{ review_count: 2, avg: 2, star_counts: [1, 0, 1, 0, 0], tag_counts: { on_time: 1 } }]);
    await as(db, ID.master, `select public.set_review_status('${first}', 'published')`);
    expect((await as<{ review_count: number }>(db, 'anon', stats))[0]?.review_count).toBe(3);
  });
  it('nobody writes the numbers or the reviews directly', async () => {
    await finish(ID.orderA);
    const id = await submit(ID.custA, ID.orderA, 4);
    expect(await errorOf(db, ID.vendorA, `update vendor_rating_stats set review_count = 999 where vendor_id = '${ID.vendorA}'`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `update reviews set rating = 5 where id = '${id}'`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `update reviews set status = 'hidden' where id = '${id}'`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `delete from reviews where id = '${id}'`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `insert into reviews (franchise_id, order_id, vendor_id, customer_id, rating) values ('${ID.fA}','${ID.orderA}','${ID.vendorA}','${ID.custA}',5)`)).not.toBeNull();
    expect(await errorOf(db, ID.custA2, `insert into review_votes (review_id, user_id) values ('${id}','${ID.custA2}')`)).not.toBeNull();
    expect(await errorOf(db, 'anon', 'select count(*) from reviews')).not.toBeNull();
  });
});

describe('the public review list', () => {
  const three = async () => {
    await finish(ID.orderA);
    const o2 = await doneOrder(ID.custA2);
    const o3 = await doneOrder(ID.custA);
    await submit(ID.custA, ID.orderA, 5, 'Great', ['on_time', 'polite'], [`${ID.custA}/p1.jpg`]);
    await submit(ID.custA2, o2, 3, 'Fine', ['on_time']);
    await submit(ID.custA, o3, 1, null);
  };
  it('anyone can read it, with first names only, sorted and filtered', async () => {
    await three();
    const ratings = async (args: string) => (await as<{ rating: number }>(db, 'anon', `select rating from public.vendor_reviews('${ID.vendorA}'${args})`)).map((r) => r.rating);
    expect(await ratings(`, 'highest'`)).toEqual([5, 3, 1]);
    expect(await ratings(`, 'lowest'`)).toEqual([1, 3, 5]);
    expect(await ratings(`, 'relevant', 3`)).toEqual([3]);
    expect(await ratings(`, 'relevant', null, true`)).toEqual([5]);
    expect(await ratings(`, 'relevant', null, false, 'polite'`)).toEqual([5]);
    expect(await ratings(`, 'newest', null, false, null, 2, 0`)).toHaveLength(2);
    const rows = await as<{ reviewer_name: string; reviewer_review_count: number }>(db, 'anon', `select reviewer_name, reviewer_review_count from public.vendor_reviews('${ID.vendorA}', 'highest')`);
    expect(rows[0]).toEqual({ reviewer_name: 'Cust', reviewer_review_count: 2 });
    expect(JSON.stringify(rows)).not.toContain('+664');
    expect(await errorOf(db, 'anon', `select * from public.vendor_reviews('${ID.vendorA}', 'cheapest')`)).toMatch(/unknown sort/);
  });
  it('hides reviews that are hidden and shops that are not approved', async () => {
    await three();
    const [first] = await as<{ id: string }>(db, ID.custA, `select id from reviews where order_id = '${ID.orderA}'`);
    await as(db, ID.staffA, `select public.set_review_status('${first!.id}', 'hidden')`);
    expect(await as(db, 'anon', `select rating from public.vendor_reviews('${ID.vendorA}', 'highest')`)).toEqual([{ rating: 3 }, { rating: 1 }]);
    expect(await as(db, 'anon', `select rating from public.vendor_reviews('${ID.vendorB}')`)).toEqual([]);
  });
});

describe('the shop reply and helpful votes', () => {
  it('only the reviewed shop can reply, and the reply can be replaced', async () => {
    await finish(ID.orderA);
    const id = await submit(ID.custA, ID.orderA, 4, 'Good');
    expect(await errorOf(db, ID.vendorA2, `select public.reply_to_review('${id}', 'Thanks')`)).toMatch(/review not found/);
    expect(await errorOf(db, ID.custA, `select public.reply_to_review('${id}', 'Thanks')`)).toMatch(/review not found/);
    expect(await errorOf(db, ID.vendorA, `select public.reply_to_review('${id}', '   ')`)).toMatch(/empty/);
    expect(await errorOf(db, ID.vendorA, `select public.reply_to_review('${id}', 'Thanks for choosing us')`)).toBeNull();
    expect((await as<{ vendor_reply: string }>(db, 'anon', listSql()))[0]?.vendor_reply).toBe('Thanks for choosing us');
    await as(db, ID.vendorA, `select public.reply_to_review('${id}', 'See you again')`);
    expect((await as<{ vendor_reply: string }>(db, 'anon', listSql()))[0]?.vendor_reply).toBe('See you again');
  });
  it('a helpful vote counts once, can be taken back, and not on your own review', async () => {
    await finish(ID.orderA);
    const id = await submit(ID.custA, ID.orderA, 4, 'Good');
    expect(await as(db, ID.custA2, `select public.set_review_helpful('${id}', true) as n`)).toEqual([{ n: 1 }]);
    expect(await as(db, ID.custA2, `select public.set_review_helpful('${id}', true) as n`)).toEqual([{ n: 1 }]);
    expect((await as<{ voted_by_me: boolean }>(db, ID.custA2, listSql()))[0]?.voted_by_me).toBe(true);
    expect((await as<{ voted_by_me: boolean }>(db, 'anon', listSql()))[0]?.voted_by_me).toBe(false);
    expect(await errorOf(db, ID.custA, `select public.set_review_helpful('${id}', true)`)).toMatch(/own review/);
    expect(await errorOf(db, ID.vendorA, `select public.set_review_helpful('${id}', true)`)).toMatch(/own review/);
    expect(await errorOf(db, 'anon', `select public.set_review_helpful('${id}', true)`)).not.toBeNull();
    expect(await as(db, ID.custA2, `select public.set_review_helpful('${id}', false) as n`)).toEqual([{ n: 0 }]);
  });
});

describe('reports and moderation', () => {
  const reviewed = async () => { await finish(ID.orderA); return submit(ID.custA, ID.orderA, 1, 'Awful'); };
  it('anyone signed in can report a review once, but not their own', async () => {
    const id = await reviewed();
    expect(await errorOf(db, ID.vendorA, `select public.report_review('${id}', 'fake', 'never came')`)).toBeNull();
    expect(await errorOf(db, ID.vendorA, `select public.report_review('${id}', 'fake', 'again')`)).toBeNull();
    expect(await as(db, ID.vendorA, 'select count(*)::int as n from review_reports')).toEqual([{ n: 1 }]);
    expect(await errorOf(db, ID.custA, `select public.report_review('${id}', 'spam', null)`)).toMatch(/own review/);
    expect(await errorOf(db, ID.vendorA, `select public.report_review('${id}', 'because', null)`)).toMatch(/unknown reason/);
    expect(await errorOf(db, 'anon', `select public.report_review('${id}', 'spam', null)`)).not.toBeNull();
    expect(await as(db, ID.custA2, 'select count(*)::int as n from review_reports')).toEqual([{ n: 0 }]);
  });
  it('franchise staff hide a reported review, other franchises and customers cannot', async () => {
    const id = await reviewed();
    await as(db, ID.vendorA, `select public.report_review('${id}', 'fake', null)`);
    await su(`insert into profiles (id, role, franchise_id, display_name, phone) values ('${STAFF_B}','franchise','${ID.fB}','Staff B','+668')`);
    const [report] = await as<{ id: string }>(db, ID.staffA, 'select id from review_reports');
    expect(await as(db, STAFF_B, 'select id from review_reports')).toEqual([]);
    expect(await errorOf(db, STAFF_B, `select public.resolve_review_report('${report!.id}', 'hide')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.custA2, `select public.resolve_review_report('${report!.id}', 'hide')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.staffA, `select public.resolve_review_report('${report!.id}', 'burn')`)).toMatch(/unknown action/);
    await as(db, ID.staffA, `select public.resolve_review_report('${report!.id}', 'hide')`);
    expect(await as(db, ID.staffA, 'select status from review_reports')).toEqual([{ status: 'hidden' }]);
    expect(await as(db, 'anon', listSql())).toEqual([]);
    expect(await as(db, 'anon', `select review_count from vendor_rating_stats where vendor_id = '${ID.vendorA}'`)).toEqual([{ review_count: 0 }]);
    expect(await as(db, ID.custA, 'select status from reviews')).toEqual([{ status: 'hidden' }]); // the author still sees it
    expect(await as(db, ID.vendorA, 'select count(*)::int as n from reviews')).toEqual([{ n: 0 }]);
  });
  it('dismissing a report leaves the review up', async () => {
    const id = await reviewed();
    await as(db, ID.vendorA, `select public.report_review('${id}', 'other', null)`);
    const [report] = await as<{ id: string }>(db, ID.master, 'select id from review_reports');
    await as(db, ID.master, `select public.resolve_review_report('${report!.id}', 'dismiss')`);
    expect(await as(db, ID.master, 'select status from review_reports')).toEqual([{ status: 'dismissed' }]);
    expect(await as(db, 'anon', 'select rating from public.vendor_reviews(\'' + ID.vendorA + '\')')).toEqual([{ rating: 1 }]);
  });
});

describe('a vendor rates a customer privately', () => {
  it('only the shop of a finished order, once, and only the shop and admins can read it', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.rate_customer('${ID.orderA}', 5, null)`)).toMatch(/after the order is done/);
    await finish(ID.orderA);
    expect(await errorOf(db, ID.vendorA2, `select public.rate_customer('${ID.orderA}', 5, null)`)).toMatch(/order not found/);
    expect(await errorOf(db, ID.custA, `select public.rate_customer('${ID.orderA}', 5, null)`)).toMatch(/order not found/);
    expect(await errorOf(db, ID.vendorA, `select public.rate_customer('${ID.orderA}', 9, null)`)).toMatch(/rating must be 1 to 5/);
    expect(await errorOf(db, ID.vendorA, `select public.rate_customer('${ID.orderA}', 4, 'Paid on time')`)).toBeNull();
    expect(await errorOf(db, ID.vendorA, `select public.rate_customer('${ID.orderA}', 5, null)`)).toMatch(/already rated/);
    expect(await as(db, ID.vendorA, 'select rating from customer_ratings')).toEqual([{ rating: 4 }]);
    expect(await as(db, ID.staffA, 'select rating from customer_ratings')).toEqual([{ rating: 4 }]);
    expect(await as(db, ID.custA, 'select rating from customer_ratings')).toEqual([]);
    expect(await as(db, ID.vendorA2, 'select rating from customer_ratings')).toEqual([]);
  });
});

describe('coins for reviews', () => {
  it('follow the rules the Master set, and nothing is paid without a rule', async () => {
    await finish(ID.orderA);
    const o2 = await doneOrder(ID.custA2);
    await submit(ID.custA2, o2, 5, 'Nice');
    const ledger = async () => (await db.query<{ user_id: string; reason: string; amount: number }>(`select user_id, reason, amount from token_ledger where reason like 'reward:review%' order by reason, user_id`)).rows;
    expect(await ledger()).toEqual([]);
    await su(`insert into reward_rules (action, audience, coins) values ('review_written','customer',5), ('review_with_photo','customer',3), ('review_5_star','vendor',7)`);
    await submit(ID.custA, ID.orderA, 5, 'Great', [], [`${ID.custA}/p1.jpg`]);
    expect(await ledger()).toEqual([
      { user_id: ID.vendorA, reason: 'reward:review_5_star', amount: 7 },
      { user_id: ID.custA, reason: 'reward:review_with_photo', amount: 3 },
      { user_id: ID.custA, reason: 'reward:review_written', amount: 5 },
    ]);
  });
});
'''

p = Patch("reviews-db")
p.create("supabase/migrations/0012_reviews.sql", SQL)
p.create("packages/db-tests/src/reviews.test.ts", TS)
p.replace_once("packages/db-tests/src/harness.ts",
  "  await db.exec(migration('0011_push_language.sql'));\n",
  "  await db.exec(migration('0011_push_language.sql'));\n  await db.exec(migration('0012_reviews.sql'));\n")
p.apply()
