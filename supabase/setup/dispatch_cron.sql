-- Per-project setup (run once in each Supabase project, TEST first). Not a numbered migration because pg_cron is not in the in-process test database.
-- Runs app.sweep_dispatch() every minute: widens open Request now searches (ringing the providers who are newly in range) and sends the booked-slot
-- "leave now" and "running late" reminders. Safe to run again.
create extension if not exists pg_cron;
select cron.unschedule(jobid) from cron.job where jobname = 'lelelolo-dispatch-sweep';
select cron.schedule('lelelolo-dispatch-sweep', '* * * * *', 'select app.sweep_dispatch()');
-- Phase 5 also needs a job (migration 0006 only schedules it when pg_cron already exists): provider phones that went quiet are taken offline.
select cron.unschedule(jobid) from cron.job where jobname = 'lelelolo-expire-idle-vendors';
select cron.schedule('lelelolo-expire-idle-vendors', '*/5 * * * *', 'select app.expire_idle_vendors(30)');
-- Phase 20: queues the invitation follow-ups (reminder, nudge) and marks providers who stayed active. Migration 0025 schedules it too when pg_cron exists.
select cron.unschedule(jobid) from cron.job where jobname = 'lelelolo-campaign-sweep';
select cron.schedule('lelelolo-campaign-sweep', '* * * * *', 'select app.sweep_campaigns()');
-- Phase 26A: the monthly affiliate payouts make themselves (first 7 days of the month, Bangkok time). Migration 0036 schedules it too when pg_cron exists.
select cron.unschedule(jobid) from cron.job where jobname = 'lelelolo-auto-payouts';
select cron.schedule('lelelolo-auto-payouts', '10 0 * * *', 'select app.run_auto_payouts()');
-- Phase 26B: tells franchise staff when an unpaid plan moves to the next stage. Migration 0037 schedules it too when pg_cron exists.
select cron.unschedule(jobid) from cron.job where jobname = 'lelelolo-unpaid-franchises';
select cron.schedule('lelelolo-unpaid-franchises', '20 * * * *', 'select app.sweep_unpaid_franchises()');
