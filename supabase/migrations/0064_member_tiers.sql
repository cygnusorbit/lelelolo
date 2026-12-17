-- Member tiers (Member, Silver, Gold, Platinum): a customer's tier comes from their rewards Level; the Master edits names, the Level each starts at and the benefits text.
-- Star rank: the average of the vendors' private ratings of this customer. Only the average is shown, only to the customer themself, only with enough ratings, and the Master can switch it off.
create table member_tiers (
  from_level integer primary key check (from_level >= 1),
  name_en text not null check (char_length(name_en) between 1 and 30),
  name_th text not null check (char_length(name_th) between 1 and 30),
  benefits_en text not null default '' check (char_length(benefits_en) <= 600),
  benefits_th text not null default '' check (char_length(benefits_th) <= 600)
);
insert into member_tiers (from_level, name_en, name_th) values (1, 'Member', 'สมาชิก'), (5, 'Silver', 'ซิลเวอร์'), (10, 'Gold', 'โกลด์'), (20, 'Platinum', 'แพลตินัม');
alter table member_tiers enable row level security;
create policy member_tiers_read on member_tiers for select to anon, authenticated using (true);
create policy member_tiers_master on member_tiers for all to authenticated using (app.is_master()) with check (app.is_master());
grant select on member_tiers to anon;
grant select, insert, update, delete on member_tiers to authenticated;

create table member_settings (
  id boolean primary key default true check (id),
  star_rank_enabled boolean not null default true,
  star_rank_min_ratings integer not null default 5 check (star_rank_min_ratings between 3 and 100)
);
insert into member_settings default values;
alter table member_settings enable row level security;
create policy member_settings_read on member_settings for select to authenticated using (true);
grant select on member_settings to authenticated;

create function public.set_member_settings(p_enabled boolean, p_min integer) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can change member settings'; end if;
  update member_settings set star_rank_enabled = p_enabled, star_rank_min_ratings = p_min;
end $$;
revoke all on function public.set_member_settings(boolean, integer) from public, anon;
grant execute on function public.set_member_settings(boolean, integer) to authenticated;

-- My tier, the next tier, and my Star rank (null until there are enough ratings or when the Master has switched it off).
create function public.my_member() returns jsonb language plpgsql stable security definer set search_path = public as $$
declare
  lvl integer := coalesce((public.my_progress() ->> 'level')::integer, 1);
  cur member_tiers; nxt member_tiers; s member_settings; n integer; avg numeric;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into cur from member_tiers where from_level <= lvl order by from_level desc limit 1;
  select * into nxt from member_tiers where from_level > lvl order by from_level limit 1;
  select * into s from member_settings;
  select count(*), avg(rating) into n, avg from customer_ratings where customer_id = auth.uid();
  return jsonb_build_object('level', lvl,
    'tier', to_jsonb(cur), 'next_tier', case when nxt.from_level is null then null else to_jsonb(nxt) end,
    'star_rank_on', s.star_rank_enabled, 'star_rank_min', s.star_rank_min_ratings, 'star_count', n,
    'star_rank', case when s.star_rank_enabled and n >= s.star_rank_min_ratings then round(avg, 1) else null end);
end $$;
revoke all on function public.my_member() from public, anon;
grant execute on function public.my_member() to authenticated;
