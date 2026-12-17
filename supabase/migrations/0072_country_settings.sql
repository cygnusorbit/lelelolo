-- Country settings: the basics every price, date and label reads. They belong to the Country and are set by the Master (plan: Release 1, Foundation).
-- The columns are added with Thailand's values so the existing Country keeps working, then every default is dropped: a new Country must be given its own values.
alter table countries
  add column time_zone text not null default 'Asia/Bangkok' check (char_length(time_zone) between 3 and 64),
  add column phone_code text not null default '+66' check (phone_code ~ '^\+[0-9]{1,4}$'),
  add column date_format text not null default 'dmy' check (date_format in ('dmy', 'mdy', 'ymd')),
  add column distance_unit text not null default 'km' check (distance_unit in ('km', 'mi'));
alter table countries alter column time_zone drop default, alter column phone_code drop default, alter column date_format drop default,
  alter column distance_unit drop default, alter column currency drop default;

-- The Country a territory belongs to; a territory with none uses the first Country created.
create function app.country_for(p_franchise uuid) returns countries language sql stable security definer set search_path = public as $$
  select c.* from countries c
  where c.id = coalesce((select f.country_id from franchises f where f.id = p_franchise), (select d.id from countries d order by d.created_at, d.id limit 1))
$$;

-- A Country's time zone must exist, and its currency cannot change once a Vendor there has an offer or an order (old prices would be wrong).
create function app.countries_check() returns trigger language plpgsql security definer set search_path = public as $$
begin
  begin
    perform now() at time zone new.time_zone;
  exception when others then
    raise exception 'unknown time zone: %', new.time_zone;
  end;
  if tg_op = 'UPDATE' and new.currency <> old.currency and (
       exists (select 1 from offers o join franchises f on f.id = o.franchise_id where coalesce(f.country_id, (select d.id from countries d order by d.created_at, d.id limit 1)) = new.id)
    or exists (select 1 from orders o join franchises f on f.id = o.franchise_id where coalesce(f.country_id, (select d.id from countries d order by d.created_at, d.id limit 1)) = new.id)
  ) then
    raise exception 'the currency of % cannot change while vendors there have offers or orders', new.code;
  end if;
  return new;
end $$;
create trigger countries_check before insert or update on countries for each row execute function app.countries_check();

-- An offer and an order always carry the currency of their Vendor's Country; whatever the app sends is replaced.
alter table orders add column currency char(3);
update offers set currency = (app.country_for(franchise_id)).currency;
update orders set currency = (app.country_for(franchise_id)).currency;
alter table orders alter column currency set not null;
alter table offers alter column currency drop default;

create function app.set_money_currency() returns trigger language plpgsql security definer set search_path = public as $$
declare cur char(3);
begin
  select c.currency into cur from app.country_for(new.franchise_id) c;
  if cur is null then raise exception 'no country is set up yet: add one under Country settings'; end if;
  new.currency := cur;
  return new;
end $$;
create trigger offers_currency before insert on offers for each row execute function app.set_money_currency();
create trigger orders_currency before insert on orders for each row execute function app.set_money_currency();

-- What the apps and the website read: the basics of the person's Country (a visitor who is not signed in gets the first Country).
-- The time zone is the territory's own when the person has one, because a territory keeps its own time zone.
create function public.my_country_settings() returns jsonb language sql stable security definer set search_path = public as $$
  select jsonb_build_object('code', c.code, 'currency', c.currency, 'language', c.default_language,
    'time_zone', coalesce((select f.timezone from franchises f where f.id = app.my_franchise()), c.time_zone),
    'phone_code', c.phone_code, 'date_format', c.date_format, 'distance_unit', c.distance_unit)
  from app.country_for(app.my_franchise()) c
$$;
revoke all on function public.my_country_settings() from public;
grant execute on function public.my_country_settings() to anon, authenticated;
