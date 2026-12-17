-- A Sponsored vendor can be limited to one Country. No Country means shown everywhere, as before.
alter table sponsored_vendors add column country_id uuid references countries(id) on delete cascade;

drop function public.set_sponsored(uuid, timestamptz, timestamptz);
create function public.set_sponsored(p_vendor uuid, p_starts timestamptz, p_ends timestamptz, p_country uuid default null) returns void language plpgsql security definer set search_path = public as $$
declare v_start timestamptz := coalesce(p_starts, now());
begin
  if not app.is_master() then raise exception 'only the master can sponsor a vendor'; end if;
  if not exists (select 1 from vendors where id = p_vendor and approved and published) then raise exception 'vendor not found'; end if;
  if p_country is not null and not exists (select 1 from countries where id = p_country) then raise exception 'country not found'; end if;
  if p_ends is not null and p_ends <= v_start then raise exception 'the end must be after the start'; end if;
  if (p_ends is null or p_ends > now())
     and (select count(*) from sponsored_vendors s where s.vendor_id <> p_vendor and s.starts_at <= now() and (s.ends_at is null or s.ends_at > now())) >= (select max_sponsored from ranking_settings)
     and v_start <= now() then raise exception 'sponsored limit reached'; end if;
  insert into sponsored_vendors (vendor_id, starts_at, ends_at, country_id, created_by) values (p_vendor, v_start, p_ends, p_country, auth.uid())
  on conflict (vendor_id) do update set starts_at = excluded.starts_at, ends_at = excluded.ends_at, country_id = excluded.country_id, created_by = excluded.created_by;
  insert into ranking_log (actor, action, detail) values (auth.uid(), 'sponsor', jsonb_build_object('vendor_id', p_vendor, 'starts', v_start, 'ends', p_ends, 'country_id', p_country));
end $$;
revoke all on function public.set_sponsored(uuid, timestamptz, timestamptz, uuid) from public, anon;
grant execute on function public.set_sponsored(uuid, timestamptz, timestamptz, uuid) to authenticated;

drop function public.sponsored_list();
create function public.sponsored_list() returns table (vendor_id uuid, shop_name text, starts_at timestamptz, ends_at timestamptz, live boolean, country_name text) language plpgsql stable security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can see sponsored vendors'; end if;
  return query select s.vendor_id, v.shop_name, s.starts_at, s.ends_at, (s.starts_at <= now() and (s.ends_at is null or s.ends_at > now())), c.name_en
    from sponsored_vendors s join vendors v on v.id = s.vendor_id left join countries c on c.id = s.country_id order by s.starts_at desc;
end $$;
revoke all on function public.sponsored_list() from public, anon;
grant execute on function public.sponsored_list() to authenticated;

-- The Sponsored flag is on for a customer only when the entry is for everyone or for the Country of the customer's territory.
create or replace function public.search_ranks() returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', sc.vendor_id, 'score', sc.score, 'pinned', p.vendor_id is not null, 'top_rated', t.vendor_id is not null,
    'sponsored', sp.vendor_id is not null)), '[]'::jsonb)
  from app.vendor_scores() sc left join vendor_pins p on p.vendor_id = sc.vendor_id left join app.top_rated_ids() t on t.vendor_id = sc.vendor_id
  left join sponsored_vendors sp on sp.vendor_id = sc.vendor_id and sp.starts_at <= now() and (sp.ends_at is null or sp.ends_at > now())
    and (sp.country_id is null or sp.country_id = (select f.country_id from franchises f where f.id = app.my_franchise()))
$$;
