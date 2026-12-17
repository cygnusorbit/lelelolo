-- 0053: the Notification prompt Home widget (customer app, Grab parity B). Keep in step with CUSTOMER_WIDGETS in packages/types/src/appearance.ts.
-- The list is as in 0022 with one new key, 'notification_prompt', right after 'promos'. The vendor list is unchanged.
create or replace function app.default_home_widgets(p_app text) returns table (widget_key text, sort_order integer)
language sql immutable set search_path = public as $$
  select t.k, (t.o * 10)::integer
  from unnest(case p_app
    when 'customer' then array['wallet', 'services', 'promos', 'notification_prompt', 'request_now', 'promo_invite', 'nearby', 'map_preview', 'coins', 'recent_orders']
    when 'vendor' then array['today', 'new_requests', 'upcoming_orders', 'rating', 'coins']
    else array[]::text[] end) with ordinality as t(k, o)
$$;

-- Lists saved before this migration (the Master's and each franchise's own) get the widget switched on, right after the promos
-- (or after the services when the list has no promos). set_home_widgets needs every known widget in a list, so older lists must have it.
insert into home_widgets (app, widget_key, franchise_id, enabled, sort_order)
  select 'customer', 'notification_prompt', l.franchise_id, true, coalesce(l.promos_sort, l.services_sort, 0) + 5
  from (select franchise_id,
               min(sort_order) filter (where widget_key = 'promos') as promos_sort,
               min(sort_order) filter (where widget_key = 'services') as services_sort
        from home_widgets where app = 'customer' group by franchise_id) l
  where not exists (select 1 from home_widgets w where w.app = 'customer' and w.widget_key = 'notification_prompt' and w.franchise_id is not distinct from l.franchise_id);
