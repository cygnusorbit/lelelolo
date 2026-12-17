-- Fix for 0054: a voucher's stock is the number LEFT. Claiming takes one off, so the Catalogue can show "N left" without anyone seeing other people's claims. 0 left = sold out.
create or replace function public.claim_voucher(p_voucher uuid) returns jsonb language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid(); v vouchers%rowtype; coin uuid; bal integer; mine integer; c voucher_claims%rowtype;
begin
  if u is null then raise exception 'sign in first'; end if;
  select * into v from vouchers where id = p_voucher for update;
  if v.id is null or not v.active or (v.ends_at is not null and v.ends_at <= now()) then raise exception 'this voucher is not available'; end if;
  if v.vendor_id = u then raise exception 'you cannot claim your own voucher'; end if;
  if v.stock is not null and v.stock <= 0 then raise exception 'this voucher is sold out'; end if;
  select count(*) into mine from voucher_claims where voucher_id = v.id and customer_id = u;
  if mine >= v.per_customer_limit then raise exception 'you already have the most of this voucher you can claim'; end if;
  select id into coin from token_types where code = 'COIN' and spendable;
  if coin is null then raise exception 'coins cannot be spent right now'; end if;
  perform app.release_user_rewards(u);
  select coalesce(sum(amount), 0) into bal from token_ledger where user_id = u and status = 'granted';
  if bal < v.coin_price then raise exception 'not enough coins'; end if;
  insert into token_ledger (user_id, token_type_id, amount, fiat_value_minor, reason) values (u, coin, -v.coin_price, 0, 'voucher:' || v.id);
  if v.stock is not null then update vouchers set stock = stock - 1 where id = v.id; end if;
  insert into voucher_claims (voucher_id, customer_id, code, coin_price, expires_at)
  values (v.id, u, upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 10)), v.coin_price, now() + (v.valid_days || ' days')::interval)
  returning * into c;
  return jsonb_build_object('id', c.id, 'code', c.code, 'expires_at', c.expires_at);
end $$;
