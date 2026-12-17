-- Coin vouchers (MASTER_PLAN Release 1.5, "vendor vouchers priced in coins that the vendor scans in store").
-- A Vendor creates a voucher with a price in coins. A Customer claims it with coins and gets a code (shown as a QR). The Vendor enters or scans the code in store to redeem it.
-- Coins only: no money moves, so there is no Stripe here. Coins leave the Customer as a negative row in token_ledger (reason 'voucher:<id>').

create table vouchers (
  id uuid primary key default gen_random_uuid(),
  vendor_id uuid not null references vendors(id) on delete cascade,
  title text not null check (char_length(title) between 1 and 80),
  coin_price integer not null check (coin_price between 1 and 100000),
  stock integer check (stock is null or stock >= 0),                      -- null = unlimited
  per_customer_limit integer not null default 1 check (per_customer_limit between 1 and 100),
  valid_days integer not null default 30 check (valid_days between 1 and 365), -- how long a claimed voucher stays usable
  ends_at timestamptz,                                                    -- last moment it can be claimed (null = no end)
  active boolean not null default true,
  created_at timestamptz not null default now()
);
create index vouchers_vendor_idx on vouchers (vendor_id);
create index vouchers_live_idx on vouchers (created_at desc) where active;

create table voucher_claims (
  id uuid primary key default gen_random_uuid(),
  voucher_id uuid not null references vouchers(id) on delete cascade,
  customer_id uuid not null references profiles(id),
  code text not null unique check (code ~ '^[0-9A-F]{10}$'),
  status text not null default 'active' check (status in ('active', 'redeemed')),
  coin_price integer not null,
  claimed_at timestamptz not null default now(),
  expires_at timestamptz not null,
  redeemed_at timestamptz,
  constraint voucher_claims_redeemed check ((status = 'redeemed') = (redeemed_at is not null))
);
create index voucher_claims_customer_idx on voucher_claims (customer_id, claimed_at desc);
create index voucher_claims_voucher_idx on voucher_claims (voucher_id);

alter table vouchers enable row level security;
alter table voucher_claims enable row level security;
-- Anyone signed in sees live vouchers; the Vendor sees all of their own; the Master sees all.
create policy vouchers_read on vouchers for select to authenticated
  using ((active and (ends_at is null or ends_at > now())) or vendor_id = auth.uid() or app.is_master());
create policy voucher_claims_read on voucher_claims for select to authenticated
  using (customer_id = auth.uid() or app.is_master()
    or exists (select 1 from vouchers v where v.id = voucher_id and v.vendor_id = auth.uid()));
revoke insert, update, delete on vouchers, voucher_claims from anon, authenticated;
grant select on vouchers, voucher_claims to authenticated;

-- A Vendor creates or edits a voucher. A Vendor can never touch another Vendor's.
create function public.save_voucher(p_id uuid, p_title text, p_price integer, p_stock integer, p_limit integer, p_valid_days integer, p_ends_at timestamptz, p_active boolean)
returns uuid language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid(); v uuid;
begin
  if u is null or not exists (select 1 from vendors where id = u) then raise exception 'only a vendor can do this'; end if;
  if p_id is null then
    insert into vouchers (vendor_id, title, coin_price, stock, per_customer_limit, valid_days, ends_at, active)
    values (u, btrim(p_title), p_price, p_stock, coalesce(p_limit, 1), coalesce(p_valid_days, 30), p_ends_at, coalesce(p_active, true)) returning id into v;
  else
    update vouchers set title = btrim(p_title), coin_price = p_price, stock = p_stock, per_customer_limit = coalesce(p_limit, 1),
      valid_days = coalesce(p_valid_days, 30), ends_at = p_ends_at, active = coalesce(p_active, true)
    where id = p_id and vendor_id = u returning id into v;
    if v is null then raise exception 'voucher not found'; end if;
  end if;
  return v;
end $$;

-- A Customer claims a voucher with coins. Stock, the per-person limit and the coin balance are checked under a lock, so two taps cannot overspend.
create function public.claim_voucher(p_voucher uuid) returns jsonb language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid(); v vouchers%rowtype; coin uuid; bal integer; taken integer; mine integer; c voucher_claims%rowtype;
begin
  if u is null then raise exception 'sign in first'; end if;
  select * into v from vouchers where id = p_voucher for update;
  if v.id is null or not v.active or (v.ends_at is not null and v.ends_at <= now()) then raise exception 'this voucher is not available'; end if;
  if v.vendor_id = u then raise exception 'you cannot claim your own voucher'; end if;
  select count(*) into taken from voucher_claims where voucher_id = v.id;
  if v.stock is not null and taken >= v.stock then raise exception 'this voucher is sold out'; end if;
  select count(*) into mine from voucher_claims where voucher_id = v.id and customer_id = u;
  if mine >= v.per_customer_limit then raise exception 'you already have the most of this voucher you can claim'; end if;
  select id into coin from token_types where code = 'COIN' and spendable;
  if coin is null then raise exception 'coins cannot be spent right now'; end if;
  perform app.release_user_rewards(u);
  select coalesce(sum(amount), 0) into bal from token_ledger where user_id = u and status = 'granted';
  if bal < v.coin_price then raise exception 'not enough coins'; end if;
  insert into token_ledger (user_id, token_type_id, amount, fiat_value_minor, reason) values (u, coin, -v.coin_price, 0, 'voucher:' || v.id);
  insert into voucher_claims (voucher_id, customer_id, code, coin_price, expires_at)
  values (v.id, u, upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 10)), v.coin_price, now() + (v.valid_days || ' days')::interval)
  returning * into c;
  return jsonb_build_object('id', c.id, 'code', c.code, 'expires_at', c.expires_at);
end $$;

-- The Vendor enters or scans a code in store. Only the Vendor who made the voucher can redeem it, once, before it expires.
create function public.redeem_voucher(p_code text) returns jsonb language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid(); c voucher_claims%rowtype; v vouchers%rowtype;
begin
  if u is null then raise exception 'sign in first'; end if;
  select * into c from voucher_claims where code = upper(btrim(coalesce(p_code, ''))) for update;
  if c.id is null then raise exception 'code not found'; end if;
  select * into v from vouchers where id = c.voucher_id;
  if v.vendor_id <> u then raise exception 'code not found'; end if;
  if c.status = 'redeemed' then raise exception 'this voucher was already used'; end if;
  if c.expires_at <= now() then raise exception 'this voucher has expired'; end if;
  update voucher_claims set status = 'redeemed', redeemed_at = now() where id = c.id;
  return jsonb_build_object('title', v.title, 'coin_price', c.coin_price);
end $$;

grant execute on function public.save_voucher(uuid, text, integer, integer, integer, integer, timestamptz, boolean) to authenticated;
grant execute on function public.claim_voucher(uuid) to authenticated;
grant execute on function public.redeem_voucher(text) to authenticated;
