-- 0052: an assigned driver who is still on the vendor's Team can attach that job to an SOS (Phase 40). Everything else in raise_sos is as in 0022.
create or replace function public.raise_sos(p_order uuid, p_lat double precision, p_lng double precision) returns uuid
language plpgsql security definer set search_path = public as $$
declare v_id uuid; v_fid uuid; v_lat double precision; v_lng double precision;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_order is not null and not exists (select 1 from orders where id = p_order and (customer_id = auth.uid() or vendor_id = auth.uid() or (assigned_driver = auth.uid() and app.drives(vendor_id, auth.uid())))) then
    raise exception 'order not found';
  end if;
  if p_lat is not null and p_lng is not null and p_lat between -90 and 90 and p_lng between -180 and 180 then v_lat := p_lat; v_lng := p_lng; end if;
  select id into v_id from sos_alerts where user_id = auth.uid() and status = 'open' and created_at > now() - interval '10 minutes' order by created_at desc limit 1;
  if v_id is not null then
    update sos_alerts set lat = coalesce(v_lat, lat), lng = coalesce(v_lng, lng), order_id = coalesce(p_order, order_id) where id = v_id;
    return v_id;
  end if;
  select coalesce((select franchise_id from orders where id = p_order), franchise_id) into v_fid from profiles where id = auth.uid();
  insert into sos_alerts (user_id, franchise_id, order_id, lat, lng) values (auth.uid(), v_fid, p_order, v_lat, v_lng) returning id into v_id;
  insert into notifications (user_id, kind, title, body, title_th, body_th, data)
    select p.id, 'alerts', 'SOS alert', 'Someone pressed SOS. Open Safety on the website.', 'แจ้งเหตุฉุกเฉิน (SOS)', 'มีผู้กดปุ่ม SOS โปรดเปิดหน้า Safety บนเว็บไซต์', jsonb_build_object('sosId', v_id)
    from profiles p where p.role = 'master' or (p.role = 'franchise' and p.franchise_id is not distinct from v_fid and v_fid is not null);
  return v_id;
end $$;
