-- Franchise pins: franchise staff pin up to max_franchise_pins of their own territory's vendors. They show first (like Pinned vendors) to customers of that territory only.
alter table ranking_settings add column max_franchise_pins integer not null default 3 check (max_franchise_pins between 0 and 20);

create table franchise_pins (
  vendor_id uuid primary key references vendors(id) on delete cascade,
  franchise_id uuid not null references franchises(id) on delete cascade,
  pinned_by uuid not null references profiles(id),
  pinned_at timestamptz not null default now()
);
create index franchise_pins_franchise on franchise_pins (franchise_id);
alter table franchise_pins enable row level security;
create policy franchise_pins_read on franchise_pins for select to authenticated using (app.is_master() or app.is_staff_of(franchise_id));
grant select on franchise_pins to authenticated;

create function public.set_franchise_pin(p_vendor uuid, p_pinned boolean) returns void language plpgsql security definer set search_path = public as $$
declare v_franchise uuid := app.my_franchise();
begin
  if v_franchise is null or not app.is_staff_of(v_franchise) then raise exception 'only franchise staff can pin a vendor'; end if;
  if p_pinned then
    if not exists (select 1 from vendors where id = p_vendor and approved and published and franchise_id = v_franchise) then raise exception 'vendor not found'; end if;
    if not exists (select 1 from franchise_pins where vendor_id = p_vendor)
       and (select count(*) from franchise_pins where franchise_id = v_franchise) >= (select max_franchise_pins from ranking_settings) then raise exception 'pin limit reached'; end if;
    insert into franchise_pins (vendor_id, franchise_id, pinned_by) values (p_vendor, v_franchise, auth.uid()) on conflict (vendor_id) do nothing;
  else
    delete from franchise_pins where vendor_id = p_vendor and franchise_id = v_franchise;
  end if;
  insert into ranking_log (actor, action, detail) values (auth.uid(), case when p_pinned then 'pin' else 'unpin' end, jsonb_build_object('vendor_id', p_vendor, 'franchise_id', v_franchise));
end $$;
revoke all on function public.set_franchise_pin(uuid, boolean) from public, anon;
grant execute on function public.set_franchise_pin(uuid, boolean) to authenticated;

-- The staff's own territory's vendors with their score, so they can choose.
create function public.franchise_pin_list() returns table (vendor_id uuid, shop_name text, score numeric, stars numeric, review_count integer, pinned boolean, pinned_by_master boolean)
language plpgsql stable security definer set search_path = public as $$
declare v_franchise uuid := app.my_franchise();
begin
  if v_franchise is null or not app.is_staff_of(v_franchise) then raise exception 'only franchise staff can see this'; end if;
  return query select sc.vendor_id, v.shop_name, sc.score, sc.stars, sc.review_count, fp.vendor_id is not null, mp.vendor_id is not null
    from app.vendor_scores() sc join vendors v on v.id = sc.vendor_id left join franchise_pins fp on fp.vendor_id = sc.vendor_id left join vendor_pins mp on mp.vendor_id = sc.vendor_id
    where v.franchise_id = v_franchise order by (fp.vendor_id is not null) desc, sc.score desc, v.shop_name;
end $$;
revoke all on function public.franchise_pin_list() from public, anon;
grant execute on function public.franchise_pin_list() to authenticated;

create function public.set_max_franchise_pins(p_max integer) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can change the ranking'; end if;
  update ranking_settings set max_franchise_pins = p_max;
  insert into ranking_log (actor, action, detail) values (auth.uid(), 'settings', jsonb_build_object('max_franchise_pins', p_max));
end $$;
revoke all on function public.set_max_franchise_pins(integer) from public, anon;
grant execute on function public.set_max_franchise_pins(integer) to authenticated;

-- The pinned flag is on for a Master pin, or for a Franchise pin of the customer's own territory.
create or replace function public.search_ranks() returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', sc.vendor_id, 'score', sc.score, 'pinned', (p.vendor_id is not null or fp.vendor_id is not null), 'top_rated', t.vendor_id is not null,
    'sponsored', sp.vendor_id is not null)), '[]'::jsonb)
  from app.vendor_scores() sc left join vendor_pins p on p.vendor_id = sc.vendor_id left join app.top_rated_ids() t on t.vendor_id = sc.vendor_id
  left join franchise_pins fp on fp.vendor_id = sc.vendor_id and fp.franchise_id = app.my_franchise()
  left join sponsored_vendors sp on sp.vendor_id = sc.vendor_id and sp.starts_at <= now() and (sp.ends_at is null or sp.ends_at > now())
    and (sp.country_id is null or sp.country_id = (select f.country_id from franchises f where f.id = app.my_franchise()))
$$;
