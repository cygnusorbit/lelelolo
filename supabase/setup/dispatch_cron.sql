-- Per-project setup (run once in each Supabase project, TEST first). Not a numbered migration because pg_cron is not in the in-process test database.
-- Runs app.sweep_dispatch() every minute: widens open Request now searches (ringing the providers who are newly in range) and sends the booked-slot
-- "leave now" and "running late" reminders. Safe to run again.
create extension if not exists pg_cron;
select cron.unschedule(jobid) from cron.job where jobname = 'lelelolo-dispatch-sweep';
select cron.schedule('lelelolo-dispatch-sweep', '* * * * *', 'select app.sweep_dispatch()');
-- Phase 5 also needs a job (migration 0006 only schedules it when pg_cron already exists): provider phones that went quiet are taken offline.
select cron.unschedule(jobid) from cron.job where jobname = 'lelelolo-expire-idle-vendors';
select cron.schedule('lelelolo-expire-idle-vendors', '*/5 * * * *', 'select app.expire_idle_vendors(30)');
