-- 0032: the beta (Phase 24A): the Master's beta settings, the Founding vendor badge and the beta progress numbers.
-- Founding vendors are the ones approved while the beta is open. The badge is recorded once and never changed by anyone.

-- ===== Settings: one row, read through functions only =====
create table beta_settings (
  singleton boolean primary key default true check (singleton),
  beta_open boolean not null default true,
  ends_on date,
  target_vendors integer check (target_vendors is null or target_vendors >= 0),
  target_jobs integer check (target_jobs is null or target_jobs >= 0),
  target_repeat integer check (target_repeat is null or target_repeat >= 0),
  founding_reward text not null default '' check (char_length(founding_reward) <= 300),
  updated_at timestamptz not null default now()
);
insert into beta_settings default values;
alter table beta_settings enable row level security;
revoke all on beta_settings from anon, authenticated; -- hosted Supabase grants new tables to both roles by default

-- Is the beta open right now? Open until the Master closes it or the end date has passed (the end date is the last open day).
create function app.beta_is_open() returns boolean
language sql stable security definer set search_path = public as $$
  select coalesce((select s.beta_open and (s.ends_on is null or s.ends_on >= current_date) from beta_settings s), false)
$$;
revoke all on function app.beta_is_open() from public, anon, authenticated;

-- What the apps and the website show to everyone: the Beta label, the end date and the founding reward text.
create function public.beta_info() returns jsonb
language sql stable security definer set search_path = public as $$
  select jsonb_build_object('open', app.beta_is_open(), 'ends_on', s.ends_on, 'reward', s.founding_reward) from beta_settings s
$$;
revoke all on function public.beta_info() from public;
grant execute on function public.beta_info() to anon, authenticated;

create function public.set_beta(p_open boolean, p_ends_on date, p_vendors integer, p_jobs integer, p_repeat integer, p_reward text) returns void
language plpgsql security definer set search_path = public as $$
declare v_reward text := btrim(coalesce(p_reward, ''));
begin
  if not app.is_master() then raise exception 'only the Master can change the beta settings'; end if;
  if char_length(v_reward) > 300 then raise exception 'the reward text is too long (300 characters at most)'; end if;
  if coalesce(p_vendors, 0) < 0 or coalesce(p_jobs, 0) < 0 or coalesce(p_repeat, 0) < 0 then raise exception 'targets cannot be negative'; end if;
  update beta_settings set beta_open = coalesce(p_open, true), ends_on = p_ends_on, target_vendors = p_vendors, target_jobs = p_jobs,
    target_repeat = p_repeat, founding_reward = v_reward, updated_at = now();
end $$;
revoke all on function public.set_beta(boolean, date, integer, integer, integer, text) from public, anon;
grant execute on function public.set_beta(boolean, date, integer, integer, integer, text) to authenticated;

-- The Master's settings and live numbers against the targets, so the end of the beta is a decision made on facts.
create function public.beta_progress() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare s beta_settings%rowtype;
begin
  if not app.is_master() then raise exception 'only the Master can see the beta numbers'; end if;
  select * into s from beta_settings;
  return jsonb_build_object(
    'beta_open', s.beta_open, 'open_now', app.beta_is_open(), 'ends_on', s.ends_on, 'founding_reward', s.founding_reward,
    'targets', jsonb_build_object('vendors', s.target_vendors, 'jobs', s.target_jobs, 'repeat', s.target_repeat),
    'vendors', (select count(*) from vendors where approved and published),
    'jobs', (select count(*) from orders where status = 'done'),
    'repeat_customers', (select count(*) from (select customer_id from orders where status = 'done' group by customer_id having count(*) >= 2) r),
    'founding_vendors', (select count(*) from vendors where founding_at is not null));
end $$;
revoke all on function public.beta_progress() from public, anon;
grant execute on function public.beta_progress() to authenticated;

-- ===== Founding vendor =====
alter table vendors add column founding_at timestamptz;
-- Everyone approved before this migration joined during the beta (only while the beta is open).
update vendors set founding_at = created_at where approved and app.beta_is_open();

-- Security definer: the trigger runs for the person saving the shop, who may not call app.beta_is_open() themselves.
create function app.stamp_founding() returns trigger language plpgsql security definer set search_path = public as $$
begin
  -- Nobody can set or clear the badge: it is copied from the old row and set only at the moment of approval.
  new.founding_at := case when tg_op = 'UPDATE' then old.founding_at else null end;
  if new.founding_at is null and new.approved and (tg_op = 'INSERT' or not old.approved) and app.beta_is_open() then new.founding_at := now(); end if;
  return new;
end $$;
revoke all on function app.stamp_founding() from public, anon, authenticated;
-- Named so that it runs after vendors_rules, which settles "approved" first.
create trigger vendors_stamp_founding before insert or update on vendors for each row execute function app.stamp_founding();

-- The public shop page also says "Founding vendor".
create or replace function public.public_shop(p_vendor uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare v vendors%rowtype; r jsonb; hide boolean;
begin
  select * into v from vendors where id = p_vendor and approved and published;
  if v.id is null then return null; end if;
  select coalesce(c.privacy_level = 'private', false) into hide from categories c where c.id = v.category_id;
  select jsonb_build_object(
    'id', v.id, 'shop_name', v.shop_name, 'description', case when hide then null else v.description end, 'address', case when hide then null else v.address end,
    'comes_to_you', v.comes_to_you, 'verified', v.verified, 'founding', v.founding_at is not null, 'theme_color', public.shop_theme(v.id),
    'online', v.online, 'schedule', v.schedule, 'profile_photo_path', v.profile_photo_path, 'logo_path', v.logo_path, 'banner_path', v.banner_path,
    'rating', (select jsonb_build_object('average', s.rating_average, 'count', s.review_count) from vendor_rating_stats s where s.vendor_id = v.id),
    'sections', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'title', s.title) order by s.sort, s.created_at) from shop_sections s where s.vendor_id = v.id), '[]'::jsonb),
    'offers', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'title', o.title, 'price_minor', o.price_minor, 'section_id', o.section_id,
                'sold_out', (not o.available) or (o.stock is not null and o.stock = 0)) order by o.title) from offers o where o.vendor_id = v.id and o.active), '[]'::jsonb)
  ) into r;
  return r;
end $$;
