-- Sponsored vendors: the Master puts chosen vendors in the Sponsored spots on the front page for a period. Set by hand, no payment yet.
-- Always labelled "Sponsored" in the apps. At most max_sponsored vendors can be live at once.
alter table ranking_settings add column max_sponsored integer not null default 3 check (max_sponsored between 0 and 20);

create table sponsored_vendors (
  vendor_id uuid primary key references vendors(id) on delete cascade,
  starts_at timestamptz not null default now(),
  ends_at timestamptz,
  created_by uuid not null references profiles(id),
  constraint sponsored_dates check (ends_at is null or ends_at > starts_at)
);
alter table sponsored_vendors enable row level security;
create policy sponsored_vendors_master on sponsored_vendors for select to authenticated using (app.is_master());
grant select on sponsored_vendors to authenticated;

create function public.set_sponsored(p_vendor uuid, p_starts timestamptz, p_ends timestamptz) returns void language plpgsql security definer set search_path = public as $$
declare v_start timestamptz := coalesce(p_starts, now());
begin
  if not app.is_master() then raise exception 'only the master can sponsor a vendor'; end if;
  if not exists (select 1 from vendors where id = p_vendor and approved and published) then raise exception 'vendor not found'; end if;
  if p_ends is not null and p_ends <= v_start then raise exception 'the end must be after the start'; end if;
  if (p_ends is null or p_ends > now())
     and (select count(*) from sponsored_vendors s where s.vendor_id <> p_vendor and s.starts_at <= now() and (s.ends_at is null or s.ends_at > now())) >= (select max_sponsored from ranking_settings)
     and v_start <= now() then raise exception 'sponsored limit reached'; end if;
  insert into sponsored_vendors (vendor_id, starts_at, ends_at, created_by) values (p_vendor, v_start, p_ends, auth.uid())
  on conflict (vendor_id) do update set starts_at = excluded.starts_at, ends_at = excluded.ends_at, created_by = excluded.created_by;
  insert into ranking_log (actor, action, detail) values (auth.uid(), 'sponsor', jsonb_build_object('vendor_id', p_vendor, 'starts', v_start, 'ends', p_ends));
end $$;
revoke all on function public.set_sponsored(uuid, timestamptz, timestamptz) from public, anon;
grant execute on function public.set_sponsored(uuid, timestamptz, timestamptz) to authenticated;

create function public.remove_sponsored(p_vendor uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can change sponsored vendors'; end if;
  delete from sponsored_vendors where vendor_id = p_vendor;
  insert into ranking_log (actor, action, detail) values (auth.uid(), 'unsponsor', jsonb_build_object('vendor_id', p_vendor));
end $$;
revoke all on function public.remove_sponsored(uuid) from public, anon;
grant execute on function public.remove_sponsored(uuid) to authenticated;

create function public.set_max_sponsored(p_max integer) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can change the ranking'; end if;
  update ranking_settings set max_sponsored = p_max;
  insert into ranking_log (actor, action, detail) values (auth.uid(), 'settings', jsonb_build_object('max_sponsored', p_max));
end $$;
revoke all on function public.set_max_sponsored(integer) from public, anon;
grant execute on function public.set_max_sponsored(integer) to authenticated;

create function public.sponsored_list() returns table (vendor_id uuid, shop_name text, starts_at timestamptz, ends_at timestamptz, live boolean) language plpgsql stable security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can see sponsored vendors'; end if;
  return query select s.vendor_id, v.shop_name, s.starts_at, s.ends_at, (s.starts_at <= now() and (s.ends_at is null or s.ends_at > now()))
    from sponsored_vendors s join vendors v on v.id = s.vendor_id order by s.starts_at desc;
end $$;
revoke all on function public.sponsored_list() from public, anon;
grant execute on function public.sponsored_list() to authenticated;

-- The apps read the Sponsored flag together with score, pin and Top rated.
create or replace function public.search_ranks() returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', sc.vendor_id, 'score', sc.score, 'pinned', p.vendor_id is not null, 'top_rated', t.vendor_id is not null,
    'sponsored', sp.vendor_id is not null)), '[]'::jsonb)
  from app.vendor_scores() sc left join vendor_pins p on p.vendor_id = sc.vendor_id left join app.top_rated_ids() t on t.vendor_id = sc.vendor_id
  left join sponsored_vendors sp on sp.vendor_id = sc.vendor_id and sp.starts_at <= now() and (sp.ends_at is null or sp.ends_at > now())
$$;
