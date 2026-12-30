-- Shop currency (MASTER_PLAN "Vendors of every kind, control levels"; decided 2026-12-30 by the user, replaces "a Vendor's currency is the one of their Country").
-- Master: the currencies a Country offers (Currencies offered), its default, and the exchange rates. Franchise: the default for its vendors and whether
-- they may change it (Vendor may change currency). Vendor: the shop's own currency, from the offered ones. The higher level wins.
-- One currency per shop. Orders keep the currency they were placed in. A change never converts a price: every item is hidden until its price is saved again.
-- Exchange rates only compare shops (Lowest price, the price filter, the "about" amount). They never charge anyone.

-- ===== Currencies: decimals and exchange rates =====
-- ISO 4217 decimals. Keep the two lists the same as packages/types/src/money.ts (a test compares them).
create function app.currency_digits(p_currency text) returns integer language sql immutable set search_path = public as $$
  select case when p_currency in ('BIF','CLP','DJF','GNF','ISK','JPY','KMF','KRW','PYG','RWF','UGX','UYI','VND','VUV','XAF','XOF','XPF') then 0
              when p_currency in ('BHD','IQD','JOD','KWD','LYD','OMR','TND') then 3 else 2 end
$$;

create table exchange_rates (
  currency char(3) primary key check (currency ~ '^[A-Z]{3}$'),
  per_usd numeric not null check (per_usd > 0),  -- how much of this currency one US dollar is worth
  updated_at timestamptz not null default now(),
  updated_by uuid references profiles(id) on delete set null
);
alter table exchange_rates enable row level security;
create policy exchange_rates_read on exchange_rates for select to anon, authenticated using (true);
grant select on exchange_rates to anon, authenticated;
revoke insert, update, delete on exchange_rates from anon, authenticated;
insert into exchange_rates (currency, per_usd) values ('USD', 1);

-- p_per_usd null removes the rate.
create function public.set_exchange_rate(p_currency text, p_per_usd numeric) returns void language plpgsql security definer set search_path = public as $$
declare c text := upper(btrim(coalesce(p_currency, '')));
begin
  if not app.is_master() then raise exception 'only the master account can do this'; end if;
  if c !~ '^[A-Z]{3}$' then raise exception 'the currency must be three capital letters, for example THB'; end if;
  if c = 'USD' then raise exception 'the US dollar is the base of every rate'; end if;
  if p_per_usd is null then delete from exchange_rates where currency = c; return; end if;
  if p_per_usd <= 0 or p_per_usd > 10000000 then raise exception 'the exchange rate must be above zero'; end if;
  insert into exchange_rates (currency, per_usd, updated_by) values (c, p_per_usd, auth.uid())
  on conflict (currency) do update set per_usd = excluded.per_usd, updated_at = now(), updated_by = excluded.updated_by;
end $$;
revoke all on function public.set_exchange_rate(text, numeric) from public, anon;
grant execute on function public.set_exchange_rate(text, numeric) to authenticated;

-- An amount in another currency, both in minor units; null when a rate is missing. For comparing only.
create function app.convert_minor(p_minor bigint, p_from text, p_to text) returns bigint language sql stable security definer set search_path = public as $$
  select case when p_from = p_to then p_minor else
    (select round(p_minor / power(10::numeric, app.currency_digits(p_from)) / f.per_usd * t.per_usd * power(10::numeric, app.currency_digits(p_to)))::bigint
     from exchange_rates f, exchange_rates t where f.currency = p_from and t.currency = p_to) end
$$;
revoke all on function app.convert_minor(bigint, text, text) from public, anon, authenticated;

-- ===== Master: Currencies offered in a Country =====
create table country_currencies (
  country_id uuid not null references countries(id) on delete cascade,
  currency char(3) not null check (currency ~ '^[A-Z]{3}$'),
  position integer not null default 0,
  primary key (country_id, currency)
);
insert into country_currencies (country_id, currency) select id, currency from countries;
alter table country_currencies enable row level security;
create policy country_currencies_read on country_currencies for select to anon, authenticated using (true);
grant select on country_currencies to anon, authenticated;
revoke insert, update, delete on country_currencies from anon, authenticated;

-- The Country's default currency is always offered (same pattern as country_languages, 0082).
create function app.sync_country_currencies() returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into country_currencies (country_id, currency, position)
  values (new.id, new.currency, coalesce((select max(position) + 1 from country_currencies where country_id = new.id), 0)) on conflict do nothing;
  return new;
end $$;
revoke all on function app.sync_country_currencies() from public, anon, authenticated;
create trigger countries_currency_sync after insert or update of currency on countries for each row execute function app.sync_country_currencies();

create function app.currency_offered(p_franchise uuid, p_currency text) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from country_currencies cc where cc.country_id = (app.country_for(p_franchise)).id and cc.currency = p_currency)
$$;
revoke all on function app.currency_offered(uuid, text) from public, anon, authenticated;

-- The currencies a franchise and its vendors may pick from, and which one is the Country's own (same idea as languages_for_franchise, 0081).
create function public.currencies_for_franchise(p_franchise uuid) returns table (currency char(3), is_default boolean) language sql stable security definer set search_path = public as $$
  select cc.currency, cc.currency = c.currency from countries c join country_currencies cc on cc.country_id = c.id
  where c.id = (app.country_for(p_franchise)).id and (app.is_master() or app.is_staff_of(p_franchise)) order by cc.position, cc.currency
$$;
revoke all on function public.currencies_for_franchise(uuid) from public, anon;
grant execute on function public.currencies_for_franchise(uuid) to authenticated;

create function public.set_country_currencies(p_country uuid, p_codes text[]) returns void language plpgsql security definer set search_path = public as $$
declare c countries%rowtype; used text;
begin
  if not app.is_master() then raise exception 'only the master account can do this'; end if;
  select * into c from countries where id = p_country;
  if c.id is null then raise exception 'country not found'; end if;
  if exists (select 1 from unnest(coalesce(p_codes, '{}')) x where x !~ '^[A-Z]{3}$') then raise exception 'the currency must be three capital letters, for example THB'; end if;
  if not (c.currency = any(coalesce(p_codes, '{}'))) then raise exception 'the default currency of a country is always offered'; end if;
  select v.currency into used from vendors v where (app.country_for(v.franchise_id)).id = p_country and not (v.currency = any(p_codes)) limit 1;
  if used is not null then raise exception 'shops still use %: change their Shop currency first', used; end if;
  select f.default_currency into used from franchises f where (app.country_for(f.id)).id = p_country and f.default_currency is not null and not (f.default_currency = any(p_codes)) limit 1;
  if used is not null then raise exception 'a franchise still uses % as its default currency', used; end if;
  delete from country_currencies where country_id = p_country;
  insert into country_currencies (country_id, currency, position) select p_country, x.c, min(x.i)::integer from unnest(p_codes) with ordinality as x(c, i) group by x.c;
end $$;
revoke all on function public.set_country_currencies(uuid, text[]) from public, anon;
grant execute on function public.set_country_currencies(uuid, text[]) to authenticated;

-- A Country's currency is now only the default for new shops, so it may change: existing shops keep their own.
create or replace function app.countries_check() returns trigger language plpgsql security definer set search_path = public as $$
begin
  begin
    perform now() at time zone new.time_zone;
  exception when others then
    raise exception 'unknown time zone: %', new.time_zone;
  end;
  return new;
end $$;

-- ===== Franchise: default currency, and whether vendors may change theirs =====
alter table franchises
  add column default_currency char(3) check (default_currency ~ '^[A-Z]{3}$'),  -- null = the Country's
  add column vendors_may_change_currency boolean not null default true;

create function app.franchise_currency(p_franchise uuid) returns text language sql stable security definer set search_path = public as $$
  select coalesce((select f.default_currency from franchises f where f.id = p_franchise), (app.country_for(p_franchise)).currency)::text
$$;
revoke all on function app.franchise_currency(uuid) from public, anon, authenticated;

create function public.set_franchise_currency(p_franchise uuid, p_currency text, p_vendors_may boolean) returns void language plpgsql security definer set search_path = public as $$
begin
  if not (app.is_master() or app.is_staff_of(p_franchise)) then raise exception 'not allowed'; end if;
  if p_currency is not null and not app.currency_offered(p_franchise, p_currency) then raise exception 'this currency is not offered here'; end if;
  update franchises set default_currency = p_currency, vendors_may_change_currency = coalesce(p_vendors_may, true) where id = p_franchise;
  if not found then raise exception 'franchise not found'; end if;
end $$;
revoke all on function public.set_franchise_currency(uuid, text, boolean) from public, anon;
grant execute on function public.set_franchise_currency(uuid, text, boolean) to authenticated;

-- ===== A record of what a franchise or the Master changed on a shop =====
create table shop_changes (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  vendor_id uuid not null references vendors(id) on delete cascade,
  changed_by uuid references profiles(id) on delete set null,
  level text not null check (level in ('vendor', 'franchise', 'master')),
  what text not null,
  before jsonb,
  after jsonb,
  created_at timestamptz not null default now()
);
create index shop_changes_vendor_idx on shop_changes (vendor_id, created_at desc);
alter table shop_changes enable row level security;
create policy shop_changes_read on shop_changes for select to authenticated using (vendor_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
revoke insert, update, delete on shop_changes from anon, authenticated;

-- Who the caller is for shop v: 'master', 'franchise', 'vendor', or null when they may not touch it.
create function app.shop_level(v vendors) returns text language sql stable security definer set search_path = public as $$
  select case when app.is_master() then 'master' when app.is_staff_of(v.franchise_id) then 'franchise' when v.id = auth.uid() then 'vendor' end
$$;
revoke all on function app.shop_level(vendors) from public, anon, authenticated;

-- ===== Vendor: the Shop currency =====
alter table vendors add column currency char(3) check (currency ~ '^[A-Z]{3}$');
alter table vendors disable trigger user;
update vendors set currency = app.franchise_currency(franchise_id);
alter table vendors enable trigger user;
alter table vendors alter column currency set not null;

-- A new shop starts with its franchise's default; a draft shop routed to a territory that does not offer its currency gets that territory's default.
-- The name sorts after vendors_z_route, which may change the franchise in the same update.
create function app.vendor_currency() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.currency is null or (tg_op = 'UPDATE' and new.franchise_id <> old.franchise_id and not app.currency_offered(new.franchise_id, new.currency)) then
    new.currency := app.franchise_currency(new.franchise_id);
  end if;
  if new.currency is null then raise exception 'no country is set up yet: add one under Country settings'; end if;
  return new;
end $$;
revoke all on function app.vendor_currency() from public, anon, authenticated;
create trigger vendors_zz_currency before insert or update on vendors for each row execute function app.vendor_currency();

-- When the currency of a shop changes, by hand or by routing: its prices are in the old currency, so they are taken off sale until they are saved again.
create function app.vendor_currency_changed() returns trigger language plpgsql security definer set search_path = public as $$
begin
  update offers set active = false where vendor_id = new.id and active and currency <> new.currency;
  update vendor_coupons set active = false where vendor_id = new.id and active and currency <> new.currency and (amount_off_minor is not null or min_total_minor > 0);
  update vendor_coupons set currency = new.currency where vendor_id = new.id and amount_off_minor is null and min_total_minor = 0;
  return new;
end $$;
revoke all on function app.vendor_currency_changed() from public, anon, authenticated;
create trigger vendors_zz_currency_changed after update on vendors for each row when (old.currency is distinct from new.currency) execute function app.vendor_currency_changed();

-- A territory moved to another Country: a default the new Country does not offer goes back to that Country's, and so do shops without items.
-- A shop with items keeps its currency (its prices are typed in it) until it is changed by hand.
create function app.franchise_country_changed() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.default_currency is not null and not app.currency_offered(new.id, new.default_currency) then update franchises set default_currency = null where id = new.id; end if;
  update vendors v set currency = app.franchise_currency(new.id)
    where v.franchise_id = new.id and not app.currency_offered(new.id, v.currency) and not exists (select 1 from offers o where o.vendor_id = v.id and o.removed_at is null);
  return new;
end $$;
revoke all on function app.franchise_country_changed() from public, anon, authenticated;
create trigger franchises_country_changed after update of country_id on franchises for each row when (old.country_id is distinct from new.country_id) execute function app.franchise_country_changed();
grant select (currency) on vendors to anon, authenticated;
grant select (currency) on offers to anon, authenticated;

create function public.set_shop_currency(p_currency text, p_vendor uuid default null) returns void language plpgsql security definer set search_path = public as $$
declare v vendors%rowtype; lvl text; c text := upper(btrim(coalesce(p_currency, '')));
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into v from vendors where id = coalesce(p_vendor, auth.uid()) for update;
  lvl := case when v.id is not null then app.shop_level(v) end;
  if lvl is null then raise exception 'not allowed'; end if;
  if lvl = 'vendor' and not (select f.vendors_may_change_currency from franchises f where f.id = v.franchise_id) then raise exception 'your franchise sets this'; end if;
  if not app.currency_offered(v.franchise_id, c) then raise exception 'this currency is not offered here'; end if;
  if c = v.currency then return; end if;
  if exists (select 1 from request_offers o join service_requests r on r.id = o.request_id where o.vendor_id = v.id and o.status = 'offered' and r.status = 'open' and r.expires_at > now()) then
    raise exception 'you have a price waiting on a request: try again in a few minutes';
  end if;
  update vendors set currency = c where id = v.id;
  insert into shop_changes (franchise_id, vendor_id, changed_by, level, what, before, after) values (v.franchise_id, v.id, auth.uid(), lvl, 'currency', to_jsonb(v.currency), to_jsonb(c));
  if lvl <> 'vendor' then perform app.queue_message(v.id, 'shop.currency_changed', jsonb_build_object('before', v.currency, 'after', c)); end if;
end $$;
revoke all on function public.set_shop_currency(text, uuid) from public, anon;
grant execute on function public.set_shop_currency(text, uuid) to authenticated;

-- What the vendor app needs to show the choice: the shop's currency, the offered ones, and whether the vendor may change it.
create function public.my_shop_currency() returns jsonb language sql stable security definer set search_path = public as $$
  select jsonb_build_object('currency', v.currency, 'may_change', f.vendors_may_change_currency,
    'offered', (select coalesce(jsonb_agg(cc.currency order by cc.position, cc.currency), '[]'::jsonb) from country_currencies cc where cc.country_id = (app.country_for(v.franchise_id)).id))
  from vendors v join franchises f on f.id = v.franchise_id where v.id = auth.uid()
$$;
revoke all on function public.my_shop_currency() from public, anon;
grant execute on function public.my_shop_currency() to authenticated;

insert into message_templates (key, title_en, body_en) values
  ('shop.currency_changed', 'Your shop currency was changed', 'Your franchise changed it from {before} to {after}. Your items are hidden until you save their new prices.');
insert into message_template_texts (key, language_code, title, body, source) values
  ('shop.currency_changed', 'th', 'สกุลเงินของร้านคุณถูกเปลี่ยน', 'แฟรนไชส์ของคุณเปลี่ยนจาก {before} เป็น {after} รายการของคุณจะถูกซ่อนจนกว่าคุณจะบันทึกราคาใหม่', 'typed');

-- ===== Offers, coupons, orders and requests carry a currency =====
-- An offer can only be on sale in the shop's currency. (0072 used the Country's currency.)
create or replace function app.set_money_currency() returns trigger language plpgsql security definer set search_path = public as $$
begin
  select v.currency into new.currency from vendors v where v.id = new.vendor_id;
  return new;
end $$;
create function app.offer_currency_guard() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.active and new.currency is distinct from (select v.currency from vendors v where v.id = new.vendor_id) then raise exception 'enter the price in the shop currency'; end if;
  return new;
end $$;
revoke all on function app.offer_currency_guard() from public, anon, authenticated;
create trigger offers_currency_guard before update on offers for each row execute function app.offer_currency_guard();

alter table vendor_coupons add column currency char(3);
update vendor_coupons c set currency = v.currency from vendors v where v.id = c.vendor_id;
alter table vendor_coupons alter column currency set not null;
create function app.coupon_currency() returns trigger language plpgsql security definer set search_path = public as $$
declare cur text;
begin
  select v.currency into cur from vendors v where v.id = new.vendor_id;
  if tg_op = 'INSERT' or (new.amount_off_minor is null and new.min_total_minor = 0) then new.currency := cur;
  elsif new.active and new.currency <> cur then raise exception 'this coupon is in another currency: make a new one';
  end if;
  return new;
end $$;
revoke all on function app.coupon_currency() from public, anon, authenticated;
create trigger vendor_coupons_currency before insert or update on vendor_coupons for each row execute function app.coupon_currency();

-- Same as 0015, plus: the currency of an order is as locked as its price.
create or replace function app.enforce_order_rules() returns trigger language plpgsql set search_path = public as $$
declare
  caller uuid := auth.uid();
  internal boolean := coalesce(current_setting('app.order_internal', true), '') = '1';
begin
  if caller is not null and not app.is_master() and not internal then
    if new.customer_id is distinct from old.customer_id or new.vendor_id is distinct from old.vendor_id
       or new.franchise_id is distinct from old.franchise_id or new.booked_start is distinct from old.booked_start
       or new.booked_end is distinct from old.booked_end or new.payment_method is distinct from old.payment_method
       or new.rounded_lat is distinct from old.rounded_lat or new.rounded_lng is distinct from old.rounded_lng
       or new.created_at is distinct from old.created_at
       or new.cancelled_at is distinct from old.cancelled_at or new.cancelled_by is distinct from old.cancelled_by
       or new.cancel_reason is distinct from old.cancel_reason or new.reschedule_count is distinct from old.reschedule_count
       or new.completion_confirmed_at is distinct from old.completion_confirmed_at or new.completion_method is distinct from old.completion_method
       or new.vendor_paid_at is distinct from old.vendor_paid_at or new.customer_paid_confirmed_at is distinct from old.customer_paid_confirmed_at
       or new.fulfilment is distinct from old.fulfilment or new.coupon_code is distinct from old.coupon_code or new.discount_minor is distinct from old.discount_minor then
      raise exception 'order details are fixed; cancel and place a new order';
    end if;
  end if;
  if new.approved_extras_minor is distinct from old.approved_extras_minor and pg_trigger_depth() < 2 then
    raise exception 'extras change only through customer approval';
  end if;
  if caller is not null and caller = old.customer_id and caller <> old.vendor_id and not app.is_master() and not internal then
    if new.status is distinct from old.status and new.status <> 'cancelled' then
      raise exception 'customers may only cancel an order';
    end if;
    if new.proof_photo_count is distinct from old.proof_photo_count then
      raise exception 'customers cannot change proof photos';
    end if;
  end if;
  if new.status is distinct from old.status then
    if not (
      (old.status = 'requested'  and new.status in ('accepted','cancelled')) or
      (old.status = 'accepted'   and new.status in ('on_the_way','started','cancelled')) or
      (old.status = 'on_the_way' and new.status in ('arrived','cancelled')) or
      (old.status = 'arrived'    and new.status in ('started','cancelled')) or
      (old.status = 'started'    and new.status in ('done','cancelled'))
    ) then
      raise exception 'illegal order transition % -> %', old.status, new.status;
    end if;
    if new.status = 'done' and new.proof_photo_count < 1 then
      raise exception 'proof photo required to mark done';
    end if;
    if new.status = 'cancelled' then
      new.cancelled_at := now();
      if not internal then
        new.cancelled_by := caller;
        new.cancel_reason := case when caller = old.vendor_id then 'vendor' when caller = old.customer_id then 'customer' else 'staff' end;
      end if;
    end if;
  end if;
  if new.locked_price_minor is distinct from old.locked_price_minor or new.currency is distinct from old.currency then
    raise exception 'price is locked';
  end if;
  return new;
end $$;

-- Request now: the budget is in the customer's Country currency, each answer in the shop's.
alter table service_requests add column currency char(3);
update service_requests set currency = (app.country_for(franchise_id)).currency;
alter table service_requests alter column currency set not null;
alter table request_offers add column currency char(3);
update request_offers o set currency = v.currency from vendors v where v.id = o.vendor_id;
alter table request_offers alter column currency set not null;
create function app.request_currency() returns trigger language plpgsql security definer set search_path = public as $$
begin
  new.currency := (app.country_for(new.franchise_id)).currency;
  return new;
end $$;
revoke all on function app.request_currency() from public, anon, authenticated;
create trigger service_requests_currency before insert on service_requests for each row execute function app.request_currency();
create trigger request_offers_currency before insert or update of price_minor on request_offers for each row execute function app.set_money_currency();

-- Same as 0110, plus the currency of the price.
create or replace function app.write_offer(v vendors, o jsonb) returns uuid language plpgsql security definer set search_path = public as $$
declare
  oid uuid := nullif(o->>'id', '')::uuid;
  old offers%rowtype;
  kind text;
  cur text := nullif(o->>'currency', '');
  pays app.payment_method[];
  dur integer; disc integer; disc_end date; st integer;
begin
  if v.category_id is null then raise exception 'choose a category first'; end if;
  if btrim(coalesce(o->>'title', '')) = '' or length(o->>'title') > 120 then raise exception 'every service needs a title (up to 120 characters)'; end if;
  if coalesce(o->>'priceMinor', '') !~ '^[0-9]{1,9}$' then raise exception 'invalid price'; end if;
  select coalesce(array_agg(x::app.payment_method), '{}') into pays from jsonb_array_elements_text(coalesce(o->'paymentMethods', '[]'::jsonb)) x;
  if cardinality(pays) = 0 then raise exception 'choose at least one payment method'; end if;
  if coalesce(o->>'discountPriceMinor', '') <> '' and (o->>'discountPriceMinor') !~ '^[0-9]{1,9}$' then raise exception 'invalid discount price'; end if;
  disc := nullif(o->>'discountPriceMinor', '')::integer;
  if disc is not null and disc >= (o->>'priceMinor')::integer then raise exception 'the discount price must be below the normal price'; end if;
  if coalesce(o->>'discountEndsOn', '') <> '' then
    if disc is null then raise exception 'a discount end date needs a discount price'; end if;
    if (o->>'discountEndsOn') !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' then raise exception 'invalid discount end date'; end if;
    disc_end := (o->>'discountEndsOn')::date;
  end if;
  if coalesce(o->>'stock', '') <> '' and (o->>'stock') !~ '^[0-9]{1,9}$' then raise exception 'stock cannot be negative'; end if;
  st := nullif(o->>'stock', '')::integer;

  if oid is not null then
    select * into old from offers where id = oid and vendor_id = v.id and removed_at is null for update;
    if not found then raise exception 'unknown offer'; end if;
  end if;
  -- The app says which currency the price was typed in. After a change of the shop currency an old price must be typed again, never reused.
  if coalesce(cur, old.currency, v.currency) <> v.currency then raise exception 'enter the price in the shop currency'; end if;
  kind := coalesce(nullif(o->>'type', ''), old.type::text, 'service');
  if kind not in ('service', 'product') then raise exception 'unknown item type'; end if;
  dur := case when kind = 'product' then null else nullif(o->>'durationMinutes', '')::integer end;

  if oid is not null then
    update offers set type = kind::app.offer_type, title = btrim(o->>'title'), price_minor = (o->>'priceMinor')::integer,
      discount_price_minor = disc, discount_ends_on = disc_end,
      price_is_from = coalesce((o->>'priceIsFrom')::boolean, false), duration_minutes = dur,
      service_location = (o->>'serviceLocation')::app.service_location, payment_methods = pays,
      active = coalesce((o->>'active')::boolean, true), category_id = v.category_id, currency = v.currency,
      -- Orders lower the stock, so it changes here only when the vendor typed a new number (the key is sent).
      stock = case when o ? 'stock' then st else stock end
    where id = oid;
  else
    if (select count(*) from offers where vendor_id = v.id and removed_at is null) >= 200 then raise exception 'too many offers'; end if;
    insert into offers (franchise_id, vendor_id, category_id, type, title, price_minor, discount_price_minor, discount_ends_on, price_is_from,
                        duration_minutes, service_location, payment_methods, active, stock)
    values (v.franchise_id, v.id, v.category_id, kind::app.offer_type, btrim(o->>'title'), (o->>'priceMinor')::integer, disc, disc_end,
            coalesce((o->>'priceIsFrom')::boolean, false), dur, (o->>'serviceLocation')::app.service_location, pays,
            coalesce((o->>'active')::boolean, true), st)
    returning id into oid;
  end if;
  return oid;
end $$;

-- Same as 0110, plus the shop currency.
create or replace function public.public_shop(p_vendor uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare v vendors%rowtype; r jsonb; hide boolean;
begin
  select * into v from vendors where id = p_vendor and approved and published;
  if v.id is null then return null; end if;
  select coalesce(c.privacy_level = 'private', false) into hide from categories c where c.id = v.category_id;
  select jsonb_build_object(
    'id', v.id, 'shop_name', v.shop_name, 'description', case when hide then null else v.description end, 'address', case when hide then null else v.address end,
    'comes_to_you', v.comes_to_you, 'verified', v.verified, 'founding', v.founding_at is not null, 'theme_color', public.shop_theme(v.id), 'currency', v.currency,
    'online', v.online, 'schedule', v.schedule, 'profile_photo_path', v.profile_photo_path, 'logo_path', v.logo_path, 'banner_path', v.banner_path,
    'rating', (select jsonb_build_object('average', s.rating_average, 'count', s.review_count) from vendor_rating_stats s where s.vendor_id = v.id),
    'sections', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'title', s.title) order by s.sort, s.created_at) from shop_sections s where s.vendor_id = v.id), '[]'::jsonb),
    'offers', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'type', o.type, 'title', o.title, 'price_minor', o.price_minor, 'section_id', o.section_id,
                'discount_price_minor', case when app.discount_live(o) then o.discount_price_minor end,
                'discount_ends_on', case when app.discount_live(o) then o.discount_ends_on end,
                'discount_percent', case when app.discount_live(o) and o.price_minor > 0 then round((o.price_minor - o.discount_price_minor) * 100.0 / o.price_minor)::integer end,
                'sold_out', (not o.available) or (o.stock is not null and o.stock = 0)) order by o.title) from offers o where o.vendor_id = v.id and o.active), '[]'::jsonb)
  ) into r;
  return r;
end $$;

-- Same as 0006, plus the currency of the budget.
drop function public.open_requests_for_vendor();
create function public.open_requests_for_vendor()
returns table (id uuid, category_id uuid, note text, budget_minor integer, payment_method app.payment_method,
               rounded_lat double precision, rounded_lng double precision, distance_m integer, created_at timestamptz, expires_at timestamptz,
               my_offer_status app.request_offer_status, my_offer_id uuid, currency char(3))
language sql stable security definer set search_path = public as $$
  select r.id, r.category_id, r.note, r.budget_minor, r.payment_method, r.rounded_lat, r.rounded_lng,
         round(app.distance_m(v.lat, v.lng, r.rounded_lat, r.rounded_lng))::integer, r.created_at, r.expires_at, o.status, o.id, r.currency
  from service_requests r
  join vendors v on v.id = auth.uid()
  left join request_offers o on o.request_id = r.id and o.vendor_id = v.id
  where app.vendor_can_answer(v.id, r.id)
  order by r.created_at desc
$$;
revoke all on function public.open_requests_for_vendor() from public, anon;
grant execute on function public.open_requests_for_vendor() to authenticated;

-- Same as 0006, plus the currency of each answer; the cheapest is found with the exchange rates.
drop function public.request_offers_for(uuid);
create function public.request_offers_for(p_request uuid)
returns table (id uuid, vendor_id uuid, shop_name text, price_minor integer, eta_minutes integer, distance_m integer, created_at timestamptz, currency char(3))
language sql stable security definer set search_path = public as $$
  select o.id, o.vendor_id, v.shop_name, o.price_minor, o.eta_minutes,
         case when v.lat is null then null else round(app.distance_m(v.lat, v.lng, r.rounded_lat, r.rounded_lng))::integer end, o.created_at, o.currency
  from request_offers o
  join service_requests r on r.id = o.request_id
  join vendors v on v.id = o.vendor_id
  where o.request_id = p_request and o.status = 'offered' and r.customer_id = auth.uid()
  order by app.convert_minor(o.price_minor, o.currency, r.currency) nulls last, o.price_minor, o.eta_minutes
$$;
revoke all on function public.request_offers_for(uuid) from public, anon;
grant execute on function public.request_offers_for(uuid) to authenticated;

-- Same as 0074, plus the currency of the item.
create or replace function public.offer_cards(p_lat double precision default null, p_lng double precision default null, p_limit integer default null) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare c countries; cap integer;
begin
  c := app.country_for(app.my_franchise());
  if c.id is null or not c.offer_cards_enabled then return '[]'::jsonb; end if;
  cap := least(coalesce(p_limit, c.offer_cards_limit), c.offer_cards_limit);
  return coalesce((select jsonb_agg(to_jsonb(r) order by r.distance_m nulls last, r.discount_percent desc, r.offer_id) from (
    select * from (
      select d.offer_id, d.vendor_id, d.shop_name, d.title, d.price_minor, d.discount_price_minor, d.discount_ends_on, d.photo_path, d.discount_percent,
             (select f.currency from offers f where f.id = d.offer_id) as currency,
             case when p_lat is null or p_lng is null or d.lat is null or d.lng is null then null
                  else round((2 * 6371000 * asin(sqrt(least(1, power(sin(radians(d.lat - p_lat) / 2), 2) + cos(radians(p_lat)) * cos(radians(d.lat)) * power(sin(radians(d.lng - p_lng) / 2), 2)))))::numeric) end as distance_m
      from app.live_discounts d where d.country_id = c.id) q
    order by q.distance_m nulls last, q.discount_percent desc, q.offer_id limit cap) r), '[]'::jsonb);
end $$;

-- Same as 0020, but the smallest order of a rule is in the Country's currency, so an order in another currency is converted first.
-- Without an exchange rate the order cannot be compared and the rule does not pay.
create or replace function app.award(p_user uuid, p_action text, p_audience text, p_order uuid default null) returns void
language plpgsql security definer set search_path = public as $$
declare
  coin uuid; r reward_rules%rowtype; tag text := 'reward:' || p_action; held boolean; f uuid;
  v_total integer; v_rating integer; v_given integer;
begin
  select id into coin from token_types where code = 'COIN' and earnable;
  if coin is null then return; end if;
  select franchise_id into f from profiles where id = p_user;
  select * into r from reward_rules
    where active and action = p_action and audience = p_audience and (franchise_id is null or franchise_id = f)
      and (starts_at is null or starts_at <= now()) and (ends_at is null or ends_at > now())
    order by franchise_id is null
    limit 1;
  if r.id is null or (r.coins <= 0 and r.xp <= 0 and r.badge_code is null) then return; end if;
  if r.min_order_minor is not null then
    select app.convert_minor(o.locked_price_minor + o.approved_extras_minor, o.currency, (app.country_for(o.franchise_id)).currency) into v_total from orders o where o.id = p_order;
    if v_total is null or v_total < r.min_order_minor then return; end if;
  end if;
  if r.min_rating is not null then
    select rv.rating into v_rating from reviews rv where rv.order_id = p_order;
    if v_rating is null or v_rating < r.min_rating then return; end if;
  end if;
  if r.once_per_user and exists (select 1 from token_ledger where user_id = p_user and reason = tag and status <> 'reversed') then return; end if;
  if r.daily_cap is not null and (select count(*) from token_ledger where user_id = p_user and reason = tag and status <> 'reversed' and created_at >= date_trunc('day', now())) >= r.daily_cap then return; end if;
  if r.weekly_cap is not null and (select count(*) from token_ledger where user_id = p_user and reason = tag and status <> 'reversed' and created_at >= date_trunc('week', now())) >= r.weekly_cap then return; end if;
  if r.budget_coins is not null then
    select coalesce(sum(amount), 0) into v_given from token_ledger where rule_id = r.id and status <> 'reversed';
    if v_given + r.coins > r.budget_coins then return; end if;
  end if;
  if (select count(*) from token_ledger where user_id = p_user and reason like 'reward:%' and status <> 'reversed' and created_at >= date_trunc('day', now())) >= 20 then
    perform app.flag_reward(p_user, 'daily_limit', p_action);
    return;
  end if;
  if r.coins > 0 or r.xp > 0 then
    held := r.hold_days > 0 and p_order is not null;
    insert into token_ledger (user_id, token_type_id, amount, fiat_value_minor, reason, status, release_at, order_id, xp, rule_id)
    values (p_user, coin, r.coins, 0, tag, case when held then 'pending' else 'granted' end, case when held then now() + (r.hold_days || ' days')::interval end, p_order, r.xp, r.id);
    if not held then perform app.add_xp(p_user, r.xp); end if;
  end if;
  if r.badge_code is not null then
    insert into user_badges (user_id, badge_code, rule_id) values (p_user, r.badge_code, r.id) on conflict do nothing;
  end if;
end $$;

-- Totals per currency, never added together: [{"currency": "THB", "amount_minor": 123}, ...], the largest number of orders first.
create function app.money_totals(p_currencies text[], p_amounts bigint[]) returns jsonb language sql immutable set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('currency', t.c, 'amount_minor', t.s) order by t.n desc, t.c), '[]'::jsonb)
  from (select x.c, sum(x.a)::bigint as s, count(*) as n from unnest(p_currencies, p_amounts) as x(c, a) group by x.c) t
$$;
revoke all on function app.money_totals(text[], bigint[]) from public, anon, authenticated;

-- Same as 0029, but every amount is a list with one total per currency. The daily chart is in the shop's currency of today.
create or replace function public.my_earnings(p_days integer default 30) returns jsonb language plpgsql stable security definer set search_path = public as $$
declare uid uuid := auth.uid(); tz text; today date; n integer := least(greatest(coalesce(p_days, 30), 1), 90); r jsonb; pro boolean; cur text;
begin
  if uid is null then raise exception 'sign in first'; end if;
  select f.timezone, v.currency into tz, cur from vendors v join franchises f on f.id = v.franchise_id where v.id = uid;
  if tz is null then raise exception 'only providers can see earnings'; end if;
  today := (now() at time zone tz)::date;
  pro := app.is_pro(uid);
  with done as (
    select o.id, o.locked_price_minor + o.approved_extras_minor as amount, o.currency::text as currency, (coalesce(o.booked_start, o.created_at) at time zone tz)::date as day
    from orders o where o.vendor_id = uid and o.status = 'done'
  ), visits as (
    select day, visits from shop_visits where vendor_id = uid and day > today - n
  )
  select jsonb_build_object(
    'today', (select jsonb_build_object('jobs', count(*), 'amounts', app.money_totals(array_agg(currency), array_agg(amount::bigint))) from done where day = today),
    'week', (select jsonb_build_object('jobs', count(*), 'amounts', app.money_totals(array_agg(currency), array_agg(amount::bigint))) from done where day > today - 7),
    'month', (select jsonb_build_object('jobs', count(*), 'amounts', app.money_totals(array_agg(currency), array_agg(amount::bigint))) from done where day > today - 30),
    'total', (select jsonb_build_object('jobs', count(*), 'amounts', app.money_totals(array_agg(currency), array_agg(amount::bigint))) from done),
    'cancelled_month', (select count(*) from orders o where o.vendor_id = uid and o.status = 'cancelled' and (coalesce(o.booked_start, o.created_at) at time zone tz)::date > today - 30),
    'pro', pro, 'currency', cur,
    'days', case when not pro then '[]'::jsonb else coalesce((select jsonb_agg(jsonb_build_object('day', g.d, 'jobs', coalesce(x.jobs, 0), 'amount_minor', coalesce(x.amount, 0), 'visits', coalesce(vi.visits, 0)) order by g.d)
                      from generate_series(today - (n - 1), today, interval '1 day') as g(d)
                      left join (select day, count(*) as jobs, sum(amount) filter (where currency = cur) as amount from done group by day) x on x.day = g.d::date
                      left join visits vi on vi.day = g.d::date), '[]'::jsonb) end,
    'visits_month', case when not pro then 0 else coalesce((select sum(visits) from shop_visits where vendor_id = uid and day > today - 30), 0) end,
    'best_sellers', case when not pro then '[]'::jsonb else coalesce((select jsonb_agg(b order by (b->>'quantity')::int desc, b->>'title') from (
        select jsonb_build_object('title', i.title, 'quantity', sum(i.quantity), 'amounts', app.money_totals(array_agg(o.currency::text), array_agg(i.price_minor::bigint * i.quantity))) as b
        from order_items i join orders o on o.id = i.order_id where o.vendor_id = uid and o.status = 'done' group by i.title order by sum(i.quantity) desc, i.title limit 5) s), '[]'::jsonb) end
  ) into r;
  return r;
end $$;

-- Same as 0029, with what each customer spent per currency.
create or replace function public.my_customers() returns jsonb language plpgsql stable security definer set search_path = public as $$
declare uid uuid := auth.uid(); r jsonb;
begin
  if uid is null or not exists (select 1 from vendors where id = uid) then raise exception 'only providers can see customers'; end if;
  if not app.is_pro(uid) then raise exception 'this is a Pro feature'; end if;
  select coalesce(jsonb_agg(c order by c->>'last_order_at' desc), '[]'::jsonb) into r from (
    select jsonb_build_object(
      'customer_id', o.customer_id, 'name', coalesce(nullif(btrim(p.display_name), ''), ''), 'jobs', count(*),
      'spent', app.money_totals(array_agg(o.currency::text), array_agg((o.locked_price_minor + o.approved_extras_minor)::bigint)), 'last_order_at', max(coalesce(o.booked_start, o.created_at)),
      'last_reminder_at', rr.sent_at,
      'can_remind', (rr.sent_at is null or rr.sent_at <= now() - interval '14 days')
                    and not exists (select 1 from user_blocks b where (b.blocker_id = o.customer_id and b.blocked_id = uid) or (b.blocker_id = uid and b.blocked_id = o.customer_id))
    ) as c
    from orders o join profiles p on p.id = o.customer_id
    left join rebook_reminders rr on rr.vendor_id = uid and rr.customer_id = o.customer_id
    where o.vendor_id = uid and o.status = 'done'
    group by o.customer_id, p.display_name, rr.sent_at
    order by max(coalesce(o.booked_start, o.created_at)) desc limit 200) s;
  return r;
end $$;

-- Same as 0007, but the value of finished orders is one total per currency.
drop function public.franchise_stats(uuid);
create function public.franchise_stats(p_franchise uuid)
returns table (vendors_total integer, vendors_pending integer, vendors_approved integer, vendors_online integer, customers integer,
               orders_30d integer, orders_done_30d integer, gross_done_30d jsonb)
language plpgsql stable security definer set search_path = public as $$
begin
  if not (app.is_master() or (p_franchise is not null and app.is_staff_of(p_franchise))) then raise exception 'not allowed'; end if;
  return query select
    (select count(*)::integer from vendors v where p_franchise is null or v.franchise_id = p_franchise),
    (select count(*)::integer from vendors v where v.approval_status = 'pending' and (p_franchise is null or v.franchise_id = p_franchise)),
    (select count(*)::integer from vendors v where v.approved and (p_franchise is null or v.franchise_id = p_franchise)),
    (select count(*)::integer from vendors v where v.online and (p_franchise is null or v.franchise_id = p_franchise)),
    (select count(*)::integer from profiles p where p.role = 'customer' and (p_franchise is null or p.franchise_id = p_franchise)),
    (select count(*)::integer from orders o where o.created_at >= now() - interval '30 days' and (p_franchise is null or o.franchise_id = p_franchise)),
    (select count(*)::integer from orders o where o.status = 'done' and o.created_at >= now() - interval '30 days' and (p_franchise is null or o.franchise_id = p_franchise)),
    (select app.money_totals(array_agg(o.currency::text), array_agg((o.locked_price_minor + o.approved_extras_minor)::bigint)) from orders o where o.status = 'done' and o.created_at >= now() - interval '30 days' and (p_franchise is null or o.franchise_id = p_franchise));
end $$;
revoke all on function public.franchise_stats(uuid) from public, anon;
grant execute on function public.franchise_stats(uuid) to authenticated;

-- Same as 0022, plus the currency of each order.
create or replace function public.export_my_data() returns jsonb
language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid();
begin
  if u is null then raise exception 'sign in first'; end if;
  return jsonb_build_object(
    'exported_at', now(),
    'profile', (select to_jsonb(p) - 'franchise_id' from profiles p where p.id = u),
    'orders', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'status', o.status, 'locked_price_minor', o.locked_price_minor, 'currency', o.currency, 'created_at', o.created_at) order by o.created_at) from orders o where o.customer_id = u or o.vendor_id = u), '[]'::jsonb),
    'reviews_written', coalesce((select jsonb_agg(jsonb_build_object('id', r.id, 'rating', r.rating, 'body', r.body, 'created_at', r.created_at) order by r.created_at) from reviews r where r.customer_id = u), '[]'::jsonb),
    'messages_sent', coalesce((select jsonb_agg(jsonb_build_object('id', m.id, 'body', m.body, 'created_at', m.created_at) order by m.created_at) from messages m where m.sender_id = u), '[]'::jsonb),
    'feedback', coalesce((select jsonb_agg(jsonb_build_object('kind', f.kind, 'message', f.message, 'created_at', f.created_at) order by f.created_at) from feedback_messages f where f.user_id = u), '[]'::jsonb),
    'blocked_people', (select count(*) from user_blocks where blocker_id = u),
    'consents', (select to_jsonb(c) - 'user_id' from user_consents c where c.user_id = u),
    'coins', coalesce((select sum(amount) from token_ledger where user_id = u and status = 'granted'), 0),
    'xp', coalesce((select xp from user_xp where user_id = u), 0),
    'saved_places', coalesce((select jsonb_agg(jsonb_build_object('kind', s.kind, 'label', s.label, 'address', s.address, 'note', s.note, 'lat', s.lat, 'lng', s.lng) order by s.created_at) from saved_places s where s.user_id = u), '[]'::jsonb),
    'emergency_contacts', coalesce((select jsonb_agg(jsonb_build_object('name', e.name, 'phone', e.phone) order by e.created_at) from emergency_contacts e where e.user_id = u), '[]'::jsonb),
    'sos_alerts', coalesce((select jsonb_agg(jsonb_build_object('created_at', a.created_at, 'status', a.status) order by a.created_at) from sos_alerts a where a.user_id = u), '[]'::jsonb)
  );
end $$;
