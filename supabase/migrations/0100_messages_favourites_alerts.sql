-- 0100: Messages as templates, step 5e-2b group 3 (favourites, place alerts, rebook reminder, invite). Same texts, now through app.queue_message.
-- The shop name and the place name are passed as values ({shop}, {place}). Only the queue_push calls change.
create or replace function app.notify_favourites() returns trigger language plpgsql security definer set search_path = public as $$
declare f record;
begin
  if new.online and not old.online and new.approved and new.published then
    for f in select customer_id from favourites where vendor_id = new.id and notify and (last_notified_at is null or last_notified_at < now() - interval '6 hours') loop
      if app.fav_alert_allowed(f.customer_id, new.id, 'online') then
        perform app.queue_message(f.customer_id, 'favourite.shop_open', jsonb_build_object('shop', new.shop_name), jsonb_build_object('kind', 'alerts', 'vendorId', new.id));
        update favourites set last_notified_at = now() where customer_id = f.customer_id and vendor_id = new.id;
      end if;
    end loop;
  end if;
  return new;
end $$;

create or replace function app.notify_favourites_coupon() returns trigger language plpgsql security definer set search_path = public as $$
declare v vendors%rowtype; f record;
begin
  select * into v from vendors where id = new.vendor_id;
  if new.active and (new.expires_at is null or new.expires_at > now()) and v.approved and v.published then
    for f in select customer_id from favourites where vendor_id = v.id and notify_coupon loop
      if app.fav_alert_allowed(f.customer_id, v.id, 'coupon') then
        perform app.queue_message(f.customer_id, 'favourite.new_coupon', jsonb_build_object('shop', v.shop_name), jsonb_build_object('kind', 'alerts', 'vendorId', v.id));
      end if;
    end loop;
  end if;
  return null;
end $$;

create or replace function app.notify_favourites_offer() returns trigger language plpgsql security definer set search_path = public as $$
declare v vendors%rowtype; f record;
begin
  select * into v from vendors where id = new.vendor_id;
  if new.active and v.approved and v.published then
    for f in select customer_id from favourites where vendor_id = v.id and notify_offer loop
      if app.fav_alert_allowed(f.customer_id, v.id, 'offer') then
        perform app.queue_message(f.customer_id, 'favourite.new_offer', jsonb_build_object('shop', v.shop_name), jsonb_build_object('kind', 'alerts', 'vendorId', v.id));
      end if;
    end loop;
  end if;
  return null;
end $$;

create or replace function app.notify_place_alerts() returns trigger language plpgsql security definer set search_path = public as $$
declare a record;
begin
  if new.approved and new.published and not (old.approved and old.published) and new.lat is not null and new.lng is not null and new.category_id is not null then
    for a in
      select distinct on (al.user_id) al.user_id, sp.label
      from place_alerts al
      join saved_places sp on sp.id = al.place_id
      join profiles pr on pr.id = al.user_id
      where al.category_id = new.category_id and pr.franchise_id = new.franchise_id and al.user_id <> new.id
        and app.metres_apart(sp.lat, sp.lng, new.lat, new.lng) <= al.radius_m
      order by al.user_id, sp.label
    loop
      if not exists (select 1 from place_alert_log where user_id = a.user_id and sent_at > now() - interval '24 hours') then
        delete from place_alert_log where user_id = a.user_id and sent_at < now() - interval '3 days';
        insert into place_alert_log (user_id) values (a.user_id);
        perform app.queue_message(a.user_id, 'alert.place_new_provider', jsonb_build_object('place', a.label, 'shop', new.shop_name), jsonb_build_object('kind', 'alerts', 'vendorId', new.id));
      end if;
    end loop;
  end if;
  return new;
end $$;

create or replace function app.on_vendor_approved() returns trigger language plpgsql security definer set search_path = public as $$
declare i handyman_invites%rowtype;
begin
  if new.approved and not old.approved then
    select * into i from handyman_invites where claimed_by = new.id and status = 'claimed';
    if i.id is not null then
      update handyman_invites set status = 'joined', joined_at = now() where id = i.id;
      perform app.award(i.customer_id, 'handyman_joined', 'customer');
      perform app.queue_message(i.customer_id, 'invite.joined', '{}'::jsonb, jsonb_build_object('kind', 'promotions'));
    end if;
  end if;
  return new;
end $$;

create or replace function public.send_rebook_reminder(p_customer uuid) returns void language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); shop text; last_sent timestamptz;
begin
  select shop_name into shop from vendors where id = uid;
  if shop is null then raise exception 'only providers can send reminders'; end if;
  if not app.is_pro(uid) then raise exception 'this is a Pro feature'; end if;
  if not exists (select 1 from orders where vendor_id = uid and customer_id = p_customer and status = 'done') then raise exception 'this person is not your customer yet'; end if;
  if exists (select 1 from user_blocks b where (b.blocker_id = p_customer and b.blocked_id = uid) or (b.blocker_id = uid and b.blocked_id = p_customer)) then raise exception 'this person cannot be reminded'; end if;
  select sent_at into last_sent from rebook_reminders where vendor_id = uid and customer_id = p_customer;
  if last_sent is not null and last_sent > now() - interval '14 days' then raise exception 'you reminded this person recently'; end if;
  insert into rebook_reminders (vendor_id, customer_id) values (uid, p_customer)
  on conflict (vendor_id, customer_id) do update set sent_at = now();
  perform app.queue_message(p_customer, 'rebook.reminder', jsonb_build_object('shop', shop), jsonb_build_object('shopId', uid, 'kind', 'promotions'));
end $$;
