-- 0115: the Driver app (apps/driver) may save its push token. Plan: section 14, "Driver app" (decided by the user 2026-12-31).
alter table device_push_tokens drop constraint device_push_tokens_app_check;
alter table device_push_tokens add constraint device_push_tokens_app_check check (app in ('customer', 'vendor', 'store', 'driver'));
