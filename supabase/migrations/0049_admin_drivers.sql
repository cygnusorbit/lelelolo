-- 0049: the Master's Drivers list (Phase 37). Read only. Master only: nobody else gets a list of drivers across vendors.
create function public.admin_drivers() returns jsonb
language plpgsql stable security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the Master can list drivers'; end if;
  return coalesce((
    select jsonb_agg(jsonb_build_object(
      'driver_id', m.driver_id, 'name', p.display_name, 'phone', p.phone, 'franchise_id', p.franchise_id,
      'vendor_id', m.vendor_id, 'shop_name', v.shop_name, 'joined_at', m.joined_at,
      'jobs_active', (select count(*) from orders o where o.assigned_driver = m.driver_id and o.vendor_id = m.vendor_id and o.status not in ('done', 'cancelled')),
      'jobs_done', (select count(*) from orders o where o.assigned_driver = m.driver_id and o.vendor_id = m.vendor_id and o.status = 'done')
    ) order by m.joined_at desc)
    from team_members m join profiles p on p.id = m.driver_id join vendors v on v.id = m.vendor_id
  ), '[]'::jsonb);
end $$;
revoke all on function public.admin_drivers() from public, anon;
grant execute on function public.admin_drivers() to authenticated;
