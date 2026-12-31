-- 0119: Address details of a delivery order (building, floor, a note for the driver). Plan: section 7, "Delivery fee and Minimum order"; section 2 for who may see it.
-- Kept apart from orders, like order_private_location: the vendor reads it only after accepting, a Team driver only while the job is assigned to them.
-- Shop staff, the franchise and the Master do not read it. Only the customer writes it, through the function below, until the order is On my way.
create table order_address (
  order_id uuid primary key references orders(id) on delete cascade,
  details text not null check (char_length(btrim(details)) between 1 and 300),
  updated_at timestamptz not null default now()
);
alter table order_address enable row level security;
revoke all on order_address from anon, authenticated;
grant select on order_address to authenticated;
create policy order_address_customer on order_address for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and o.customer_id = auth.uid()));
-- The same rule as private_loc_vendor_after_accept (0048).
create policy order_address_vendor_after_accept on order_address for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver)) and o.status <> 'requested' and o.status <> 'cancelled'));

-- Empty text removes the details.
create function public.set_order_address(p_order uuid, p_details text) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; txt text := btrim(coalesce(p_details, ''));
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order for update;
  if o.id is null or o.customer_id <> auth.uid() then raise exception 'order not found'; end if;
  if o.fulfilment <> 'delivery' then raise exception 'address details are for delivery orders'; end if;
  if o.status not in ('requested', 'accepted') then raise exception 'the address details can no longer change'; end if;
  if char_length(txt) > 300 then raise exception 'the address details are too long'; end if;
  if txt = '' then
    delete from order_address where order_id = p_order;
  else
    insert into order_address (order_id, details) values (p_order, txt)
    on conflict (order_id) do update set details = excluded.details, updated_at = now();
  end if;
end $$;
revoke all on function public.set_order_address(uuid, text) from public, anon;
grant execute on function public.set_order_address(uuid, text) to authenticated;

-- Live updates on an open order page (skipped where the realtime publication does not exist, e.g. the test engine). Same pattern as 0003.
do $$ begin
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime') then
    alter publication supabase_realtime add table order_address;
  end if;
end $$;
